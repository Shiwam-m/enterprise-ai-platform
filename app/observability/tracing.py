import os
from langsmith import traceable
from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


def configure_tracing() -> None:
    """Apply LangSmith / LangChain tracing settings from application config."""
    tracing_enabled = "true" if settings.LANGCHAIN_TRACING_V2 else "false"
    os.environ["LANGCHAIN_TRACING_V2"] = tracing_enabled
    os.environ["LANGSMITH_TRACING"] = tracing_enabled

    if settings.LANGCHAIN_ENDPOINT:
        os.environ["LANGCHAIN_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT
        os.environ["LANGSMITH_ENDPOINT"] = settings.LANGCHAIN_ENDPOINT

    if settings.LANGCHAIN_API_KEY:
        os.environ["LANGCHAIN_API_KEY"] = settings.LANGCHAIN_API_KEY
        os.environ["LANGSMITH_API_KEY"] = settings.LANGCHAIN_API_KEY

    if settings.LANGCHAIN_PROJECT:
        os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT
        os.environ["LANGSMITH_PROJECT"] = settings.LANGCHAIN_PROJECT

    logger.info("LangSmith tracing configured (enabled=%s)", tracing_enabled)


__all__ = ["configure_tracing", "traceable"]
