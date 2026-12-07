from fastapi import APIRouter
from app.core.exceptions import ValidationError
from app.core.logger import get_logger
from app.modules.prompt_generation.schema import PromptRequest, PromptResponse
from app.modules.prompt_generation.service import prompt_engine_service
from app.observability.tracing import traceable

logger = get_logger(__name__)
router = APIRouter(prefix="/prompt", tags=["Prompt Generation"])


@router.post("", response_model=PromptResponse)
@traceable(run_type="chain", name="prompt_generation_request")
def generate_prompt(request: PromptRequest) -> PromptResponse:
    logger.info("Received /prompt request")
    try:
        return prompt_engine_service.generate_prompt(request.prompt)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
