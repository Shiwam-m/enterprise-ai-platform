from app.modules.prompt_generation.services.chunker import document_chunker

def main() -> None: 
    sample_text = """
    ICICI Group Corporate Brand Guidelines. 
    
    The Brand Guidelines has been formulated to maintain a consistent image of ICICI Bank. 
    These guidelines define the correct usage of the ICICI corporate identity and brand elements.
    """

    chunks = document_chunker.split(
        text=sample_text, 
        page_number=1
    )


    print("=" * 80)
    print(f"Total chunks: {len(chunks)}")
    print("=" * 80)

    for index, chunk in enumerate(chunks, start=1):
        print(f"\n--- Chunk {index} ---")
        print(f"Page: {chunk.page_number}")
        print(chunk.content)


if __name__ == "__main__":
    main()