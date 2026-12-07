from app.infrastructure.database.vector_db.vector_store import get_vector_store
from app.core.logger import get_logger
from app.observability.tracing import traceable

logger = get_logger(__name__)


@traceable(run_type="retriever", name="vector_retrieval")
def retrieve_documents(
    query: str,
    tenant_ids: list[str],
    knowledge_base: str | None = None,
    company_name: str | None = None,
    document_type: str | None = None,
    k: int = 3,
    location: list[str] | None = None,
):
    try:
        vector_store = get_vector_store()

        filter_data = {}

        if tenant_ids:
            filter_data["tenant_id"] = {"$in": tenant_ids}

        if location:
            if isinstance(location, list):
                filter_data["location"] = {"$in": location}
            else:
                filter_data["location"] = location

        if knowledge_base:
            filter_data["knowledge_base"] = knowledge_base

        if company_name:
            filter_data["company_name"] = company_name

        if document_type:
            filter_data["document_type"] = document_type

        result = vector_store.similarity_search_with_score(
            query=query,
            k=k,
            filter=filter_data,
        )
        logger.debug("Similarity search returned %d candidate(s)", len(result))

        docs = []
        for doc, score in result:
            if score < 1.2:
                docs.append(doc)

        logger.info("Filtered %d/%d documents under score threshold", len(docs), len(result))
        return docs

    except Exception as exc:
        logger.error("Retrieval failed: %s", exc, exc_info=True)
        raise
