from app.modules.prompt_generation.services.retriever import (prompt_retriever)
from app.modules.prompt_generation.services.context_builder import (context_builder)
from app.modules.prompt_generation.services.prompt_generator import (prompt_generator)


def main() -> None:

    user_prompt = (
        "Generate an ICICI Bank logo banner following the brand guidelines."
        # "Generate an ICICI debit card image "
        # "following the corporate brand guidelines."
    )

    print("=" * 80)
    print("PROMPT GENERATION TEST")
    print("=" * 80)
    print("\nUSER PROMPT")
    print("-" * 80)
    print(user_prompt)

    # 1. Retrieve relevant documents
    print("\nRetrieving documents...")
    documents = prompt_retriever.retrieve(user_prompt)
    print(f"Documents retrieved: {len(documents)}")

    # 2. Build context
    print("\nBuilding context...")
    context = context_builder.build(documents)

    # 3. Generate final prompt
    print("\nGenerating prompt...")
    final_prompt = prompt_generator.generate(
        user_prompt=user_prompt,
        context=context,
    )

    print("\n" + "=" * 80)
    print("FINAL IMAGE GENERATION PROMPT")
    print("=" * 80)

    print(final_prompt)

if __name__ == "__main__":
    main()