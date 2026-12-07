from fastapi import APIRouter
from fastapi.responses import JSONResponse
from app.observability.metrics import check_readiness, metrics_registry

router = APIRouter(tags=["System"])


@router.get("/")
def root():
    return {
        "service": "Enterprise AI Platform",
        "version": "1.0.0",
        "status": "running",
        "docs_url": "/docs",
    }


@router.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "Enterprise AI Platform",
        "version": "1.0.0",
    }


@router.get("/health/ready")
def health_ready():
    ready, checks = check_readiness()
    payload = {
        "status": "ready" if ready else "degraded",
        "checks": checks,
    }
    return JSONResponse(status_code=200 if ready else 503, content=payload)


@router.get("/metrics")
def metrics():
    return metrics_registry.snapshot()
