from app.modules.prompt_generation.services.retriever import prompt_retriever

def main() -> None:
    query = (
        "Generate an ICICI debit card image"
        "Following the corporate brand guidelinces."
    )

    documents = prompt_retriever.retrieve(query)


    print("=" * 80) 
    print("PROMPT ENGINE RETRIEVAL") 
    print("=" * 80) 

    print(f"Query: {query}") 
    print(f"Documents retrieved: {len(documents)}")


    for index, document in enumerate(documents, start=1): 

        print("\n" + "-" * 80) 
        print(f"RESULT {index}") 
        print("-" * 80) 

        print( f"Source: " f"{document.metadata.get('source')}" ) 
        print( f"Page: " f"{document.metadata.get('page_number')}" ) 
        print("\nContent:") 
        # print(document.page_content[:1000]) 
        print(document.page_content) 

if __name__ == "__main__": 
    main()