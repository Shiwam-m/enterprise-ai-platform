from pathlib import Path
from langchain_core.documents import Document
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.infrastructure.database.vector_db.vector_store import get_prompt_vector_store
from app.modules.prompt_generation.services.chunker import document_chunker
from app.modules.prompt_generation.services.pdf_retriever import pdf_retriever

logger = get_logger(__name__)


class VectorIngestionService:
    """
    Responsible for ingesting PDF content into the Prompt Engine vector store.
    """

    @traceable(run_type="tool", name="prompt_pdf_ingestion")
    def ingest_pdf(self, pdf_path: Path) -> int:
        pages = pdf_retriever.load_pdf(pdf_path)
        documents: list[Document] = []

        for page in pages:
            chunks = document_chunker.split(
                text=page.content,
                page_number=page.page_number,
            )

            for chunk in chunks:
                document = Document(
                    page_content=chunk.content,
                    metadata={
                        "source": pdf_path.name,
                        "page_number": chunk.page_number,
                        "document_type": "brand_guidelines",
                        "company": "ICICI",
                    },
                )
                documents.append(document)

        if not documents:
            return 0

        vector_store = get_prompt_vector_store()
        vector_store.add_documents(documents)
        logger.info("Ingested %d chunks from %s into prompt store", len(documents), pdf_path.name)
        return len(documents)


vector_ingestion_services = VectorIngestionService()
