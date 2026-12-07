from datetime import datetime, timezone
from langchain_core.documents import Document
from langchain_postgres import PGVector
from langsmith import traceable
from app.core.config import settings
from app.core.logger import get_logger
from app.infrastructure.llm.ollama_client import get_embeddings

logger = get_logger(__name__)
_vector_stores: dict[tuple[str, str], PGVector] = {}


@traceable(run_type="tool")
def get_vector_store(
    collection_name: str | None = None,
    connection: str | None = None,
) -> PGVector:
    """Return a cached PGVector instance keyed by (connection, collection_name)."""
    resolved_collection = collection_name or settings.VECTOR_COLLECTION
    resolved_connection = connection or settings.DATABASE_URL
    cache_key = (resolved_connection, resolved_collection)

    if cache_key not in _vector_stores:
        try:
            _vector_stores[cache_key] = PGVector(
                embeddings=get_embeddings(),
                collection_name=resolved_collection,
                connection=resolved_connection,
                use_jsonb=True,
            )
            logger.info("Initialized PGVector store for collection '%s'", resolved_collection)
        except Exception:
            logger.exception("Failed to initialize vector store for '%s'", resolved_collection)
            raise

    return _vector_stores[cache_key]


def get_prompt_vector_store() -> PGVector:
    """Return the PGVector store dedicated to the Prompt Generation Engine."""
    return get_vector_store(
        collection_name="prompt_engine_documents",
        connection=settings.PROMPT_DATABASE_URL,
    )


@traceable(run_type="tool")
def update_specific_chunk(chunk_id: str, new_text: str, existing_metadata: dict | None):
    """
    Updates the text content of an existing chunk only.
    Explicitly deletes the old ID first and then inserts the new document to prevent duplicates.
    Automatically retrieves and preserves all original metadata to ensure database filters still match.
    """
    try:
        vs = get_vector_store()

        check_exists = vs.similarity_search(
            query="",
            k=1,
            filter={"chunk_id": chunk_id},
        )
        if not check_exists:
            raise ValueError(f"Chunk ID '{chunk_id}' does not exist in database.")

        original_doc = check_exists[0]
        merged_metadata = dict(original_doc.metadata)

        if existing_metadata:
            merged_metadata.update(existing_metadata)

        merged_metadata["chunk_id"] = chunk_id
        merged_metadata["updated_at"] = datetime.now(timezone.utc).isoformat()

        doc = Document(
            page_content=new_text,
            metadata=merged_metadata,
        )

        logger.info("Purging old record for chunk_id: %s", chunk_id)
        vs.delete(ids=[chunk_id])

        vs.add_documents([doc], ids=[chunk_id])

        logger.info("Successfully replaced chunk %s with new text and embedding.", chunk_id)
        return True

    except Exception as exc:
        logger.error("Failed to update the chunk %s: %s", chunk_id, exc, exc_info=True)
        raise
