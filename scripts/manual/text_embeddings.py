from app.core.config import settings
from app.modules.prompt_generation.services.chunker import document_chunker
from app.modules.prompt_generation.services.embedding_service import embedding_service
from app.modules.prompt_generation.services.pdf_retriever import pdf_retriever


PDF_PATH = settings.KNOWLEDGE_BASE_DIR / "icici" / "ICICI_Group_Brand_Guidelines_Manual.pdf"


def main() -> None: 
    pages = pdf_retriever.load_pdf(PDF_PATH)

    all_chunks = []
    for page in pages:
        chunks = document_chunker.split(
            text=page.content, 
            page_number=page.page_number
        )

        all_chunks.extend(chunks)

    print("=" * 80)
    print("DOCUMENT")
    print("=" * 80)
    print(f"Pages : {len(pages)}")
    print(f"Chunks : {len(all_chunks)}")


    embeddings = embedding_service.embed_chunks(all_chunks)
    print("\n" + "=" * 80) 
    print("EMBEDDINGS") 
    print("=" * 80)



    print(f"Chunks embedded : {len(embeddings)}") 
    if embeddings: 
        print( f"Vector dimension: {len(embeddings[0])}" ) 
    print("\nFirst vector preview:") 
    print(embeddings[0][:10])


if __name__=="__main__":
    main()