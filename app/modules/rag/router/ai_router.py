from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel

from app.core.logger import get_logger
from app.infrastructure.llm.ollama_client import get_chat_llm
from app.modules.rag.router.router_prompt import ROUTER_SYSTEM_PROMPT
from app.observability.tracing import traceable

logger = get_logger(__name__)


class RouteResponse(BaseModel):
    route: str
    banks: list[str]


router_llm = get_chat_llm(temperature=0.0)
structured_llm = router_llm.with_structured_output(RouteResponse)

router_prompt = ChatPromptTemplate.from_messages([
    ("system", ROUTER_SYSTEM_PROMPT),
    ("human", "{question}"),
])

router_chain = router_prompt | structured_llm


@traceable(run_type="chain", name="rag_ai_router")
def detect_route(question: str) -> RouteResponse:
    """
    Detects whether the question is:
    - General Chat
    - Single Bank
    - Multiple Banks
    """
    response = router_chain.invoke({"question": question})
    logger.info("AI router detected route=%s banks=%s", response.route, response.banks)
    return response
