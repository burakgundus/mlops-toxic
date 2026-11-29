"""Prometheus metrics for prediction requests and processed comments."""

from time import perf_counter

from fastapi import Request
from prometheus_client import CollectorRegistry, Counter, Histogram
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

PREDICTION_ROUTES = ("/predict", "/predict/batch")


class PredictionMetrics:
    def __init__(self) -> None:
        self.registry = CollectorRegistry()
        self.requests = Counter(
            "toxic_prediction_requests_total",
            "Prediction HTTP requests by status class",
            ("route", "status_class"),
            registry=self.registry,
        )
        self.latency = Histogram(
            "toxic_prediction_request_duration_seconds",
            "Prediction HTTP response latency in seconds",
            ("route",),
            buckets=(0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
            registry=self.registry,
        )
        self.empty = Counter(
            "toxic_prediction_empty_requests_total",
            "Prediction requests rejected for blank text or an empty comment list",
            registry=self.registry,
        )
        self.comments = Counter(
            "toxic_prediction_comments_total",
            "Successfully analysed comments by review outcome",
            ("outcome",),
            registry=self.registry,
        )
        for route in PREDICTION_ROUTES:
            self.latency.labels(route)
            for status_class in ("2xx", "4xx", "5xx"):
                self.requests.labels(route, status_class)
        for outcome in ("flagged", "unflagged"):
            self.comments.labels(outcome)

    async def observe_request(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        route = request.url.path
        if request.method != "POST" or route not in PREDICTION_ROUTES:
            return await call_next(request)
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            self.requests.labels(route, f"{status // 100}xx").inc()
            self.latency.labels(route).observe(perf_counter() - start)

    def record_comments(self, total: int, flagged: int) -> None:
        self.comments.labels("flagged").inc(flagged)
        self.comments.labels("unflagged").inc(total - flagged)
