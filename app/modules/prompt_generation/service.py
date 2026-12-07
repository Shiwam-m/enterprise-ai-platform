from app.core.logger import get_logger
from app.modules.prompt_generation.schema import PromptResponse
from app.modules.prompt_generation.services.context_builder import context_builder
from app.modules.prompt_generation.services.prompt_generator import prompt_generator
from app.modules.prompt_generation.services.retriever import prompt_retriever
from app.observability.tracing import traceable

logger = get_logger(__name__)


class PromptGenerationService:
    """Business logic orchestrating prompt retrieval, context formatting, and LLM synthesis."""

    @traceable(run_type="chain", name="prompt_generation_service")
    def generate_prompt(self, user_prompt: str) -> PromptResponse:
        documents = prompt_retriever.retrieve(user_prompt)
        retrieved_context = context_builder.build(documents)
        final_prompt = prompt_generator.generate(
            user_prompt=user_prompt,
            context=retrieved_context,
        )
        logger.debug("Generated final prompt (%d chars)", len(final_prompt))

        return PromptResponse(
            user_prompt=user_prompt,
            retrieved_context=retrieved_context,
            final_prompt=final_prompt,
        )


prompt_engine_service = PromptGenerationService()
