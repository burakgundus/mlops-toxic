"""HTTP serving for the pyfunc model registered by the training pipeline."""

import hashlib
import logging
import math
import os
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol, cast

import joblib
import mlflow
import mlflow.pyfunc
import pandas as pd
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field
from sklearn.pipeline import Pipeline
from starlette.middleware.base import RequestResponseEndpoint

from src.api.metrics import PREDICTION_ROUTES, PredictionMetrics
from src.config import load_config
from src.pipelines.toxic_classifier import DECISION_THRESHOLD

logger = logging.getLogger(__name__)
LABELS = ("toxic", "severe_toxic", "obscene", "threat", "insult", "identity_hate")


class ProbabilityModel(Protocol):
    def predict(self, data: pd.DataFrame) -> pd.DataFrame: ...


model_pipeline: ProbabilityModel | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    global model_pipeline
    cfg = load_config()
    mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", cfg["mlflow"]["tracking_uri"]))
    model_uri = os.getenv("MODEL_URI", f"models:/{cfg['mlflow']['registered_model_name']}/Staging")
    model_pipeline = None
    # Registry loading writes metadata beside the downloaded model. Keep those
    # writes in a private cache, even when the artifact store is mounted read-only.
    with TemporaryDirectory(prefix="toxic-model-") as model_cache:
        try:
            model_pipeline = cast(
                ProbabilityModel, mlflow.pyfunc.load_model(model_uri, dst_path=model_cache)
            )
            logger.info("Loaded model %s", model_uri)
        except Exception:
            logger.exception(
                "Cannot load model %s; restart after the model is available", model_uri
            )
        try:
            yield
        finally:
            model_pipeline = None


app = FastAPI(title="Toxic Language Detection API", version="1.0.0", lifespan=lifespan)
UI_DIRECTORY = Path(__file__).resolve().parent / "static"
app.mount("/ui-assets", StaticFiles(directory=UI_DIRECTORY), name="ui-assets")
metrics = PredictionMetrics() if os.getenv("ENABLE_METRICS") == "true" else None


@app.middleware("http")
async def monitor_predictions(request: Request, call_next: RequestResponseEndpoint) -> Response:
    if metrics is None:
        return await call_next(request)
    return await metrics.observe_request(request, call_next)


@app.get("/metrics", include_in_schema=False)
def prometheus_metrics() -> Response:
    if metrics is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(
        generate_latest(metrics.registry), headers={"Content-Type": CONTENT_TYPE_LATEST}
    )


@app.exception_handler(RequestValidationError)
async def validate_prediction_request(request: Request, exc: RequestValidationError) -> Response:
    if (
        metrics is not None
        and request.method == "POST"
        and request.url.path in PREDICTION_ROUTES
        and any(
            (error["type"] == "string_too_short" and error["loc"][-1] == "text")
            or (error["type"] == "too_short" and error["loc"] == ("body", "comments"))
            for error in exc.errors()
        )
    ):
        metrics.empty.inc()
    return await request_validation_exception_handler(request, exc)


@app.get("/", response_class=FileResponse, include_in_schema=False)
def home() -> FileResponse:
    """Serve the local moderation workspace from the same origin as the API."""
    return FileResponse(
        UI_DIRECTORY / "index.html",
        headers={
            "Cache-Control": "no-cache",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "connect-src 'self'; img-src 'self' data:; object-src 'none'; "
                "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
            ),
        },
    )


class CommentRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000, description="Comment to classify")


class CommentResponse(BaseModel):
    text: str
    probabilities: dict[str, float]
    is_toxic: bool
    flagged_labels: list[str]


class TurkishResponse(BaseModel):
    offensive_score: float
    threshold: float
    flagged: bool


@lru_cache(maxsize=1)
def _turkish_pilot() -> tuple[Pipeline, float]:
    path = UI_DIRECTORY.parent / "models" / "turkish-offensive.joblib"
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != "f002406f85fa4c984747d4d7e5f307484cf7292a8e5b9b350f2794dd9b6809c7":
            raise ValueError("Unexpected Turkish pilot artifact")
        stream.seek(0)
        artifact = joblib.load(stream)
    return artifact["pipeline"], float(artifact["threshold"])


@app.post("/predict/tr", response_model=TurkishResponse, tags=["Inference"])
def predict_turkish(request: CommentRequest) -> TurkishResponse:
    return _turkish_results([request])[0]


def _turkish_results(comments: list[CommentRequest]) -> list[TurkishResponse]:
    texts = [re.sub(r"\s+", " ", item.text).strip() for item in comments]
    if not all(texts):
        raise HTTPException(status_code=400, detail="Türkçe bir yorum girin.")
    try:
        model, threshold = _turkish_pilot()
    except (OSError, ValueError) as exc:
        logger.exception("Turkish pilot unavailable")
        raise HTTPException(status_code=503, detail="Türkçe pilot yüklenemedi.") from exc
    results = []
    # Bound character n-gram memory for large batches on the demo server.
    for start in range(0, len(texts), 5):
        for value in model.predict_proba(texts[start : start + 5])[:, 1]:
            score = float(value)
            results.append(
                TurkishResponse(
                    offensive_score=score, threshold=threshold, flagged=score >= threshold
                )
            )
    return results


class BatchCommentRequest(BaseModel):
    comments: list[CommentRequest] = Field(min_length=1, max_length=100)


@app.post("/predict/tr/batch", tags=["Inference"])
def predict_turkish_batch(request: BatchCommentRequest) -> dict[str, list[TurkishResponse]]:
    return {"results": _turkish_results(request.comments)}


class BatchCommentResponse(BaseModel):
    results: list[CommentResponse]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    environment: str


@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health_check() -> HealthResponse:
    """Liveness: the process can handle HTTP requests."""
    return HealthResponse(
        status="healthy",
        model_loaded=model_pipeline is not None,
        environment=os.getenv("APP_ENV", "local"),
    )


@app.get("/ready", response_model=HealthResponse, tags=["Health"])
def readiness_check(response: Response) -> HealthResponse:
    """Readiness: a model has been loaded for inference."""
    if model_pipeline is None:
        raise HTTPException(status_code=503, detail="Model is not available.")
    revision = os.getenv("SOURCE_REVISION")
    if revision:
        response.headers["X-Source-Revision"] = revision
    return health_check()


@app.post("/predict", response_model=CommentResponse, tags=["Inference"])
def predict_comment(request: CommentRequest) -> CommentResponse:
    return _predict_texts([request.text])[0]


@app.post("/predict/batch", response_model=BatchCommentResponse, tags=["Inference"])
def predict_comments(request: BatchCommentRequest) -> BatchCommentResponse:
    """Classify up to 100 comments in one model call, preserving input order."""
    return BatchCommentResponse(results=_predict_texts([item.text for item in request.comments]))


def _predict_texts(raw_texts: list[str]) -> list[CommentResponse]:
    texts = [text.strip() for text in raw_texts]
    if any(not text for text in texts):
        if metrics is not None:
            metrics.empty.inc()
        raise HTTPException(status_code=400, detail="Comment text cannot be empty.")
    if model_pipeline is None:
        raise HTTPException(status_code=503, detail="Model is not available.")
    try:
        predictions = model_pipeline.predict(pd.DataFrame({"comment_text": texts}))
        if len(predictions) != len(texts) or set(predictions.columns) != set(LABELS):
            raise ValueError("Model output must contain one row per comment and all six labels")
        results: list[CommentResponse] = []
        for index, text in enumerate(texts):
            probabilities = {label: float(predictions.iloc[index][label]) for label in LABELS}
            if any(not math.isfinite(p) or not 0 <= p <= 1 for p in probabilities.values()):
                raise ValueError("Model returned an invalid probability")
            flagged = [label for label, p in probabilities.items() if p >= DECISION_THRESHOLD]
            results.append(
                CommentResponse(
                    text=text,
                    probabilities={label: round(p, 4) for label, p in probabilities.items()},
                    is_toxic=bool(flagged),
                    flagged_labels=flagged,
                )
            )
    except Exception as exc:
        logger.exception("Inference failed")
        raise HTTPException(status_code=500, detail="Model inference failed.") from exc
    if metrics is not None:
        metrics.record_comments(len(results), sum(result.is_toxic for result in results))
    return results
