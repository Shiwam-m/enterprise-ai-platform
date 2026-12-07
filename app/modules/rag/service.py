from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.rag.retrieval.retriever import retrieve_documents
from app.modules.rag.generation.rag_chain import build_rag_chain
from app.modules.rag.prompts.system_prompt import SYSTEM_PROMPT
from app.modules.rag.router.ai_router import detect_route
from app.modules.rag.chat.general_chat import general_chat

logger = get_logger(__name__)
chain = build_rag_chain()


@traceable(name="enterprise_rag_request")
def ask_question(question: str):
    route = detect_route(question)
    logger.info("Routed query | route=%s | banks=%s", route.route, route.banks)

    if route.route == "general_chat":
        return general_chat(question)

    if not route.banks:
        logger.warning("Router returned route=%s with empty banks; skipping unfiltered search", route.route)
        return {
            "route": route.route,
            "tenant_ids": [],
            "documents_retrieved": 0,
            "response": "No relevant documents found.",
            "retrieved_chunks": [],
        }

    docs = retrieve_documents(
        query=question,
        tenant_ids=route.banks,
    )
    logger.info("Retrieved %d documents for tenants=%s", len(docs), route.banks)

    if not docs:
        return {
            "route": route.route,
            "tenant_ids": route.banks,
            "documents_retrieved": 0,
            "response": "No relevant documents found.",
            "retrieved_chunks": [],
        }

    context = "\n\n".join([doc.page_content for doc in docs])
    logger.debug("Built RAG context (%d chars)", len(context))

    response = chain.invoke({
        "system_prompt": SYSTEM_PROMPT,
        "context": context,
        "question": question,
    })

    retrieved_metadata = [
        {
            "chunk_id": doc.metadata.get("chunk_id"),
            "snippet": doc.page_content[:100],
        }
        for doc in docs
    ]

    return {
        "route": route.route,
        "tenant_ids": route.banks,
        "documents_retrieved": len(docs),
        "response": response.content,
        "retrieved_chunks": retrieved_metadata,
    }
