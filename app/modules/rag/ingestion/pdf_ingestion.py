from datetime import datetime, timezone
from uuid import uuid4

from app.core.exceptions import ValidationError
from app.core.logger import get_logger
from app.infrastructure.database.vector_db.vector_store import get_vector_store
from app.modules.rag.ingestion.loader import load_pdf
from app.modules.rag.ingestion.splitter import get_text_splitter
from app.observability.tracing import traceable

logger = get_logger(__name__)


@traceable(run_type="tool", name="pdf_ingestion")
def ingest_pdf(
    file_path: str,
    tenant_ids: list[str],
    knowledge_base: str,
    company_name: str,
    document_type: str,
    location: str | None = None,
):
    if not tenant_ids:
        raise ValidationError("tenant_ids must contain at least one tenant ID.")

    try:
        logger.info("Ingesting PDF | tenant=%s | file=%s", tenant_ids, file_path)

        docs = load_pdf(file_path)

        splitter = get_text_splitter()
        split_docs = splitter.split_documents(docs)

        doc_ids = []
        uploaded_at = datetime.now(timezone.utc).isoformat()
        for doc in split_docs:
            chunk_id = str(uuid4())

            doc.metadata.update({
                "chunk_id": chunk_id,
                "tenant_id": tenant_ids[0],
                "knowledge_base": knowledge_base,
                "company_name": company_name,
                "document_type": document_type,
                "location": location,
                "source": file_path,
                "uploaded_at": uploaded_at,
            })

            doc_ids.append(chunk_id)

        vs = get_vector_store()

        BATCH_SIZE = 32
        total_chunks = len(split_docs)
        logger.info("Total chunks to ingest: %d. Uploading in batches of %d...", total_chunks, BATCH_SIZE)

        for i in range(0, total_chunks, BATCH_SIZE):
            batch_docs = split_docs[i : i + BATCH_SIZE]
            batch_ids = doc_ids[i : i + BATCH_SIZE]

            logger.info(
                "Ingesting batch %d/%d (%d chunks)...",
                (i // BATCH_SIZE) + 1,
                (total_chunks + BATCH_SIZE - 1) // BATCH_SIZE,
                len(batch_docs),
            )
            vs.add_documents(batch_docs, ids=batch_ids)

        logger.info("Stored %d chunks successfully!", total_chunks)
        return total_chunks

    except Exception as exc:
        logger.error("Ingestion failed: %s", exc, exc_info=True)
        raise
