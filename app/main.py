from fastapi import FastAPI
from app.api.routes import router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logger import setup_logger
from app.observability.middleware import register_observability_middleware
from app.observability.tracing import configure_tracing

setup_logger("app")
configure_tracing()
settings.ensure_storage_dirs()

app = FastAPI(
    title="Enterprise AI Platform",
    version="1.0.0",
    description="Modular Enterprise AI Platform (RAG, Web/RSS Crawler, Image Assistant, Prompt Engine).",
)
register_observability_middleware(app)
register_exception_handlers(app)
app.include_router(router)
