import os
from PIL import Image
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.image_generation.models.diffusion_model import diffusion_service
from app.modules.image_generation.services.retrieval import search_image
from app.modules.image_generation.utils.image_utils import save_image

logger = get_logger(__name__)


@traceable(run_type="tool", name="generate_text_image")
def generate_text_image(prompt):
    logger.info("Generating image from text prompt")
    image = diffusion_service.generate_text(prompt)
    return save_image(image)


@traceable(run_type="tool", name="generate_from_image")
def generate_from_image(image_path, prompt):
    logger.info("Generating image from reference image | prompt=%s", prompt)

    input_image = Image.open(image_path).convert("RGB")
    similar = search_image(input_image, top_k=3)

    logger.debug("Retrieved %d similar reference image(s)", len(similar))
    for i, item in enumerate(similar, 1):
        logger.debug("%d. %s (score=%.4f)", i, item["image"], item["score"])

    context = ",".join(os.path.basename(item["image"]) for item in similar)
    final_prompt = f"""
    {prompt}

    Reference style:
    {context}

    premium banking card
    realistic
    high quality
    """
    logger.debug("Final prompt sent to Stable Diffusion: %s", final_prompt.strip())

    result = diffusion_service.generate_image(final_prompt, input_image)
    return save_image(result)
