from pathlib import Path
import shutil
import uuid
from fastapi import UploadFile
from PIL import UnidentifiedImageError
from app.core.config import settings
from app.core.exceptions import ValidationError
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.image_generation.services.intent import detect_intent, Intent
from app.modules.image_generation.services.retrieval import search_text
from app.modules.image_generation.services.image_generator import (
    generate_text_image,
    generate_from_image,
)
from app.modules.rag.service import ask_question

logger = get_logger(__name__)
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class ImageGenerationService:

    @traceable(run_type="chain", name="image_assistant")
    def process_request(self, query: str, image_file: UploadFile | None = None):
        intent = detect_intent(query=query, has_image=image_file is not None)
        logger.info("Image assistant intent=%s has_image=%s", intent.value, image_file is not None)

        if intent == Intent.CHAT:
            rag_result = ask_question(query)
            if isinstance(rag_result, dict):
                return {"intent": "chat", **rag_result}
            return {"intent": "chat", "response": rag_result}

        if intent == Intent.IMAGE_SEARCH:
            return {
                "intent": "image_search",
                "results": search_text(query),
            }

        if intent == Intent.IMAGE_GENERATION:
            if image_file is None:
                image = generate_text_image(query)
            else:
                safe_name = Path(image_file.filename or "upload.png").name
                suffix = Path(safe_name).suffix.lower() or ".png"
                if suffix not in ALLOWED_IMAGE_EXTENSIONS:
                    raise ValidationError(f"Unsupported image file extension: {suffix}")

                settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
                temp_path = settings.TEMP_DIR / f"{uuid.uuid4().hex}_{safe_name}"

                try:
                    with open(temp_path, "wb") as buffer:
                        shutil.copyfileobj(image_file.file, buffer)
                    image = generate_from_image(temp_path, query)
                except UnidentifiedImageError as exc:
                    raise ValidationError("Uploaded file is not a valid image.") from exc
                finally:
                    temp_path.unlink(missing_ok=True)

            return {
                "intent": "image_generation",
                "image": image,
            }

        raise ValidationError("Invalid Request")


image_service = ImageGenerationService()
