import argparse
import os
from app.core.config import settings
from app.core.logger import get_logger
from app.observability.tracing import configure_tracing

logger = get_logger("app.scripts.ingest_scraped_data")

SOURCE_MAPPING = {
    "ICICI_Bank": {
        "tenant_ids": ["icici"],
        "company_name": "icici",
        "knowledge_base": "website",
        "document_type": "website",
    },
    "HDFC_Bank": {
        "tenant_ids": ["hdfc"],
        "company_name": "hdfc",
        "knowledge_base": "website",
        "document_type": "website",
    },
    "SBI_BANK": {
        "tenant_ids": ["sbi"],
        "company_name": "sbi",
        "knowledge_base": "website",
        "document_type": "website",
    },
    "IndiaToday": {
        "tenant_ids": ["news"],
        "company_name": "IndiaToday",
        "knowledge_base": "news",
        "document_type": "news_article",
    },
    "NDTV": {
        "tenant_ids": ["news"],
        "company_name": "NDTV",
        "knowledge_base": "news",
        "document_type": "news_article",
    },
}


def _is_already_ingested(vector_store, file_path: str) -> bool:
    existing = vector_store.similarity_search(query="", k=1, filter={"source": file_path})
    return bool(existing)


def ingest_scraped_directory(
    base_dir: str | None = None,
    force: bool = False,
    dry_run: bool = False,
) -> dict[str, int]:
    """Batch-ingest scraped Markdown files into the RAG PGVector store."""
    target_dir = base_dir or str(settings.DATA_DIR)
    if not os.path.isdir(target_dir):
        raise FileNotFoundError(f"Scraped data directory not found: {target_dir}")

    stats = {"processed": 0, "skipped_existing": 0, "skipped_unmapped": 0}
    vector_store = None
    ingest_markdown = None

    if not dry_run:
        from app.infrastructure.database.vector_db.vector_store import get_vector_store
        from app.modules.rag.ingestion.markdown_ingestion import ingest_markdown as _ingest_markdown

        ingest_markdown = _ingest_markdown
        if not force:
            vector_store = get_vector_store()

    for category in sorted(os.listdir(target_dir)):
        category_path = os.path.join(target_dir, category)
        if not os.path.isdir(category_path):
            continue

        for folder in sorted(os.listdir(category_path)):
            folder_path = os.path.join(category_path, folder)
            if not os.path.isdir(folder_path):
                continue

            config = SOURCE_MAPPING.get(folder)
            if not config:
                logger.warning("Skipping unmapped folder: %s", folder)
                stats["skipped_unmapped"] += 1
                continue

            logger.info("Processing folder: %s", folder)
            for file in sorted(os.listdir(folder_path)):
                if not file.endswith(".md"):
                    continue

                file_path = os.path.join(folder_path, file)
                if not dry_run and not force and _is_already_ingested(vector_store, file_path):
                    logger.debug("Skipping already ingested file: %s", file_path)
                    stats["skipped_existing"] += 1
                    continue

                if dry_run:
                    logger.info("[DRY RUN] Would ingest: %s", file_path)
                    stats["processed"] += 1
                    continue

                logger.info("Ingesting: %s", file_path)
                ingest_markdown(
                    file_path=file_path,
                    tenant_ids=config["tenant_ids"],
                    knowledge_base=config["knowledge_base"],
                    company_name=config["company_name"],
                    document_type=config["document_type"],
                    location="India",
                )
                stats["processed"] += 1

    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest scraped Markdown files into PGVector.")
    parser.add_argument("--dry-run", action="store_true", help="List files without touching PGVector.")
    parser.add_argument("--force", action="store_true", help="Ingest even if source already exists in PGVector.")
    args = parser.parse_args()

    configure_tracing()
    summary = ingest_scraped_directory(force=args.force, dry_run=args.dry_run)
    logger.info("Ingestion finished: %s", summary)


if __name__ == "__main__":
    main()
