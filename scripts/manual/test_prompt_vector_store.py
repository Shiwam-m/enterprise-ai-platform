from app.infrastructure.database.vector_db.vector_store import get_prompt_vector_store

def main() -> None: 
    vector_store = get_prompt_vector_store()

    print("=" * 80)
    print("PROMPT ENGINE VECTOR STORE")
    print("=" * 80)

    print("Vector store initialized successfully.") 
    print(f"Collection: {vector_store.collection_name}")


if __name__=="__main__":
    main()