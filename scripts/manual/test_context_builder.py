from app.modules.prompt_generation.services.context_builder import (context_builder)
from app.modules.prompt_generation.services.retriever import (prompt_retriever)


def main() -> None:

    query = (
        "Generate an ICICI debit card image "
        "following the corporate brand guidelines."
    )

    # 1. Retrieve relevant documents
    documents = prompt_retriever.retrieve(query)

    # 2. Build context
    context = context_builder.build(documents)

    # 3. Print everything
    print("=" * 80)
    print("USER PROMPT")
    print("=" * 80)

    print(query)

    print("\n" + "=" * 80)
    print("RETRIEVED CONTEXT")
    print("=" * 80)

    print(context)


if __name__ == "__main__":
    main()