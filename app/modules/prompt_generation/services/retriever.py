from langchain_core.documents import Document
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.infrastructure.database.vector_db.vector_store import get_prompt_vector_store

logger = get_logger(__name__)


class PromptRetriever:
    """
    Retrieves relevant documents from the Prompt Engine vector database.
    """

    def __init__(self, top_k: int = 10) -> None:
        if top_k <= 0:
            raise ValueError("Top_k must be greater then zero.")
        self.top_k = top_k

    @traceable(run_type="retriever", name="prompt_retrieval")
    def retrieve(self, query: str) -> list[Document]:
        if not query.strip():
            raise ValueError("Query cann't be empty.")

        vector_store = get_prompt_vector_store()
        documents = vector_store.similarity_search(query=query, k=self.top_k)
        logger.info("Retrieved %d prompt guideline chunk(s)", len(documents))
        return documents


prompt_retriever = PromptRetriever(top_k=10)
