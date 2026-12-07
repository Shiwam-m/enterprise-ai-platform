from langchain_core.prompts import ChatPromptTemplate
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.infrastructure.llm.ollama_client import get_chat_llm

logger = get_logger(__name__)


class PromptGenerator:
    """
    Converts a user request and retrieved knowledge
    into a final image-generation prompt.
    """

    def __init__(self) -> None:
        self.llm = self._create_llm()

    def _create_llm(self):
        return get_chat_llm(temperature=0.2)

    @traceable(run_type="chain", name="prompt_generator")
    def generate(self, user_prompt: str, context: str) -> str:
        if not user_prompt.strip():
            raise ValueError("User prompt cannot be empty.")

        prompt_template = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    """
                    You are an expert image-generation prompt writer.

                    Convert the user's image request into a detailed
                    image-generation prompt using the supplied document context.

                    Rules:

                    1. Use the retrieved context when relevant.
                    2. Do not invent unsupported brand requirements.
                    3. Do not claim that a guideline exists unless it is
                    supported by the retrieved context.
                    4. Preserve the user's requested subject.
                    5. Include visual details when supported by the context
                    or naturally required by the user's request.
                    6. Return ONLY the final image-generation prompt.
                    """,
                ),
                (
                    "human",
                    """
                    USER REQUEST:
                    {user_prompt}
                    RETRIEVED DOCUMENT CONTEXT:
                    {context}

                    Generate the final image-generation prompt.
                    """,
                ),
            ]
        )

        messages = prompt_template.format_messages(
            user_prompt=user_prompt,
            context=context,
        )

        logger.info("Generating image prompt via LLM")
        response = self.llm.invoke(messages)
        return response.content.strip()


prompt_generator = PromptGenerator()
