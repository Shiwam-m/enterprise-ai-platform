from langchain_core.documents import Document
from app.observability.tracing import traceable


class ContextBuilder:
    """
    Converts retrieved Documents into a single structured
    context string that can be provided to an LLM.
    """

    @traceable(run_type="tool", name="prompt_context_builder")
    def build(self, documents: list[Document]) -> str:
        if not documents:
            return ""

        context_parts: list[str] = []

        for index, document in enumerate(documents, start=1):
            source = document.metadata.get("source", "Unknown")
            page_number = document.metadata.get("page_number", "Unknown")

            context_parts.append(
                f"[SOURCE {index}]\n"
                f"Document: {source}\n"
                f"Page: {page_number}\n"
                f"Content:\n"
                f"{document.page_content.strip()}"
            )

        return "\n\n".join(context_parts)


context_builder = ContextBuilder()
