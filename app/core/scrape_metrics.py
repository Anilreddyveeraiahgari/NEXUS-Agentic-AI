import time
import secrets

from pathlib import Path
from fastapi import Request, HTTPException, Response
from prometheus_client import (
    CollectorRegistry, Counter, Histogram,
    ProcessCollector, generate_latest,
    CONTENT_TYPE_LATEST
)

registry = CollectorRegistry()
ProcessCollector(registry=registry)

requests = Counter(
    "nexus_http_requests_total",
    "HTTP requests",
    ["status"],
    registry=registry
)

latency = Histogram(
    "nexus_http_request_duration_seconds",
    "HTTP request latency",
    buckets=(0.1, 0.5, 1, 2, 5, 10, 30, 60, 120),
    registry=registry
)


def install_metrics(app):

    @app.middleware("http")
    async def monitor(request, call_next):
        if request.url.path == "/internal/metrics":
            return await call_next(request)

        start = time.perf_counter()
        status = 500

        try:
            response = await call_next(request)
            status = response.status_code
            return response

        finally:
            requests.labels(status=str(status)).inc()
            latency.observe(time.perf_counter() - start)

    @app.get("/internal/metrics", include_in_schema=False)
    async def scrape(request: Request):

        path = Path("/run/secrets/nexus_metrics_token")

        if not path.is_file():
            raise HTTPException(status_code=404)

        expected = "Bearer " + path.read_text().strip()
        supplied = request.headers.get("authorization", "")

        if not secrets.compare_digest(
            supplied.encode(), expected.encode()
        ):
            raise HTTPException(status_code=401)

        return Response(
            content=generate_latest(registry),
            headers={
                "Content-Type": CONTENT_TYPE_LATEST,
                "Cache-Control": "no-store"
            }
        )
