from app.core.config import settings
from app.modules.prompt_generation.services.vector_ingestion import vector_ingestion_services


PDF_PATH = settings.KNOWLEDGE_BASE_DIR / "icici" / "ICICI_Group_Brand_Guidelines_Manual.pdf"


def main() -> None: 

    print("=" * 80)
    print("PROMPT ENGINE PDF INGESTION")
    print("=" * 80)

    count = vector_ingestion_services.ingest_pdf(PDF_PATH)

    print(f"\n Documents stored: {count}")


if __name__=="__main__":
    main()