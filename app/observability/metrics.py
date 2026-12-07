from collections import defaultdict
import threading
from sqlalchemy import text
from app.core.config import settings
from app.infrastructure.database.postgres import engine, prompt_engine


class MetricsRegistry:
    """Thread-safe in-memory HTTP request and latency metrics."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._total_requests = 0
        self._total_errors = 0
        self._route_stats: dict[str, dict[str, float | int]] = defaultdict(
            lambda: {"count": 0, "errors": 0, "total_latency_ms": 0.0}
        )

    def record_request(self, route_key: str, status_code: int, latency_ms: float) -> None:
        is_error = status_code >= 500
        with self._lock:
            self._total_requests += 1
            if is_error:
                self._total_errors += 1

            stat = self._route_stats[route_key]
            stat["count"] += 1
            if is_error:
                stat["errors"] += 1
            stat["total_latency_ms"] += latency_ms

    def snapshot(self) -> dict:
        with self._lock:
            routes = {}
            for key, stat in sorted(self._route_stats.items()):
                count = stat["count"]
                avg_ms = round(stat["total_latency_ms"] / count, 2) if count else 0.0
                routes[key] = {
                    "count": count,
                    "errors": stat["errors"],
                    "avg_latency_ms": avg_ms,
                }
            return {
                "total_requests": self._total_requests,
                "total_errors": self._total_errors,
                "routes": routes,
            }


metrics_registry = MetricsRegistry()


def _check_postgres(db_engine) -> dict:
    try:
        with db_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "up"}
    except Exception as exc:
        return {"status": "down", "detail": str(exc)}


def check_readiness() -> tuple[bool, dict]:
    """Check connectivity to PostgreSQL databases and critical local configuration."""
    rag_db = _check_postgres(engine)
    prompt_db = _check_postgres(prompt_engine)
    model_path_ok = bool(settings.MODEL_PATH and settings.MODEL_PATH.exists())

    checks = {
        "rag_postgres": rag_db,
        "prompt_postgres": prompt_db,
        "diffusion_model_path": {
            "status": "configured" if model_path_ok else "missing_or_unset"
        },
    }
    ready = rag_db["status"] == "up" and prompt_db["status"] == "up"
    return ready, checks
