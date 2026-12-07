from app.core.logger import get_logger
from app.infrastructure.llm.ollama_client import get_chat_llm
from app.observability.tracing import traceable

logger = get_logger(__name__)
chat_llm = get_chat_llm(temperature=0.0)


@traceable(run_type="chain", name="rag_general_chat")
def general_chat(question: str):
    logger.info("Handling general_chat query")
    response = chat_llm.invoke(question)
    return {
        "route": "General Chat",
        "response": response.content,
    }
