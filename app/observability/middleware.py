import time
import uuid
from fastapi import FastAPI, Request
from app.core.logger import get_logger
from app.observability.context import request_id_var
from app.observability.metrics import metrics_registry

logger = get_logger(__name__)


def register_observability_middleware(app: FastAPI) -> None:
    """Attach request correlation ID, latency timing, and metrics collection."""

    @app.middleware("http")
    async def observability_middleware(request: Request, call_next):
        req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
        token = request_id_var.set(req_id)
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            response.headers["X-Request-ID"] = req_id
            response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
            return response
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            route_key = f"{request.method} {request.url.path}"
            metrics_registry.record_request(route_key, status_code, elapsed_ms)
            logger.info("%s %s -> %s (%.2fms)", request.method, request.url.path, status_code, elapsed_ms)
            request_id_var.reset(token)
