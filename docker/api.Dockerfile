# syntax=docker/dockerfile:1
FROM python:3.11-slim-bookworm AS builder

ENV PIP_NO_CACHE_DIR=1 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_IN_PROJECT=1 \
    POETRY_KEYRING_ENABLED=false
WORKDIR /app
RUN pip install poetry==2.5.1
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root --no-ansi

FROM python:3.11-slim-bookworm AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    APP_ENV=prod \
    HOME=/home/app
WORKDIR /app
RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --create-home app
COPY --from=builder /app/.venv /app/.venv
COPY src ./src
COPY config ./config
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=120s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready', timeout=3).close()"]
CMD ["uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM runtime AS release

ARG SOURCE_REVISION
ARG MODEL_SOURCE
LABEL org.opencontainers.image.revision=$SOURCE_REVISION \
    io.mlops-toxic.model.source=$MODEL_SOURCE
COPY --from=model_artifact --chown=10001:10001 / /opt/model/
ENV MODEL_URI=/opt/model \
    MLFLOW_TRACKING_URI=file:///tmp/mlflow \
    SOURCE_REVISION=$SOURCE_REVISION \
    OPENBLAS_NUM_THREADS=1 \
    OMP_NUM_THREADS=1

FROM runtime AS default
