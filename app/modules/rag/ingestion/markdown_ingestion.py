from datetime import datetime, timezone
import os
from uuid import uuid4
from app.core.exceptions import ValidationError
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.rag.ingestion.markdown_loader import load_markdown
from app.modules.rag.ingestion.splitter import get_text_splitter
from app.infrastructure.database.vector_db.vector_store import get_vector_store

logger = get_logger(__name__)


@traceable(run_type="tool", name="markdown_ingestion")
def ingest_markdown(
    file_path: str,
    tenant_ids: list[str],
    knowledge_base: str,
    company_name: str,
    document_type: str,
    location: str | None = None,
):
    if not tenant_ids:
        raise ValidationError("tenant_ids must contain at least one tenant ID.")

    docs = load_markdown(file_path)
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
    vs.add_documents(split_docs, ids=doc_ids)
    logger.info("Ingested %s -> %d markdown chunks", os.path.basename(file_path), len(split_docs))
