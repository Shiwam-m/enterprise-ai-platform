from langchain_ollama import ChatOllama, OllamaEmbeddings
from langsmith import traceable
from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.core.logger import get_logger

logger = get_logger(__name__)


def get_chat_llm(model: str | None = None, temperature: float = 0.0) -> ChatOllama:
    """Create a configured ChatOllama instance."""
    model_name = model or settings.OLLAMA_MODEL
    if not model_name:
        raise ConfigurationError("OLLAMA_MODEL is not configured.")
    return ChatOllama(model=model_name, temperature=temperature)


@traceable(run_type="tool")
def get_embeddings(model: str | None = None) -> OllamaEmbeddings:
    """Create and return an Ollama embedding model instance."""
    model_name = model or settings.EMBED_MODEL
    if not model_name:
        raise ConfigurationError("EMBED_MODEL is not configured.")

    logger.info("Initializing embedding model: %s", model_name)
    return OllamaEmbeddings(model=model_name)
