"""Metrics count requests and comments separately without exposing input text."""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.api import main
from src.api.metrics import PredictionMetrics


def test_metrics_are_disabled_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "metrics", None)
    assert TestClient(main.app).get("/metrics").status_code == 404


def test_metrics_record_success_and_errors_without_comment_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Model:
        def predict(self, data: pd.DataFrame) -> pd.DataFrame:
            return pd.DataFrame({label: [0.2, 0.8] for label in main.LABELS})

    tracker = PredictionMetrics()
    monkeypatch.setattr(main, "metrics", tracker)
    monkeypatch.setattr(main, "model_pipeline", Model())
    client = TestClient(main.app)
    valid = {"comments": [{"text": "private first comment"}, {"text": "private second comment"}]}
    assert client.post("/predict/batch", json=valid).status_code == 200
    assert client.post("/predict/batch", json={"comments": []}).status_code == 422
    assert client.post("/predict", json={"text": ""}).status_code == 422
    assert client.post("/predict", json={"text": "  "}).status_code == 400
    assert client.post("/predict", json={"different_field": ""}).status_code == 422
    monkeypatch.setattr(main, "model_pipeline", None)
    assert client.post("/predict/batch", json=valid).status_code == 503
    assert client.get("/ready").status_code == 503
    assert client.post("/unknown", json=valid).status_code == 404

    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "private" not in response.text
    assert "/unknown" not in response.text
    assert "/ready" not in response.text
    registry = tracker.registry
    assert registry.get_sample_value("toxic_prediction_empty_requests_total") == 3
    for outcome in ("flagged", "unflagged"):
        assert (
            registry.get_sample_value("toxic_prediction_comments_total", {"outcome": outcome}) == 1
        )
    for status_class, count in (("2xx", 1), ("4xx", 1), ("5xx", 1)):
        labels = {"route": "/predict/batch", "status_class": status_class}
        assert registry.get_sample_value("toxic_prediction_requests_total", labels) == count
    assert (
        registry.get_sample_value(
            "toxic_prediction_request_duration_seconds_count", {"route": "/predict/batch"}
        )
        == 3
    )
