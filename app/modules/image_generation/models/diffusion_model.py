import threading
import torch
from diffusers import StableDiffusionPipeline, StableDiffusionImg2ImgPipeline
from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.core.logger import get_logger

logger = get_logger(__name__)


class DiffusionService:
    """Thread-safe lazy-loading Stable Diffusion txt2img and img2img service."""

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.text_pipe = None
        self.image_pipe = None
        self._lock = threading.Lock()

    def _load_pipelines(self):
        if self.text_pipe is not None and self.image_pipe is not None:
            return

        with self._lock:
            if self.text_pipe is not None and self.image_pipe is not None:
                return

            if not settings.MODEL_PATH:
                raise ConfigurationError("MODEL_PATH is not configured in settings.")

            logger.info("Loading Stable Diffusion pipelines on device=%s", self.device)
            self.text_pipe = StableDiffusionPipeline.from_single_file(
                str(settings.MODEL_PATH), torch_dtype=torch.float16
            ).to(self.device)
            self.image_pipe = StableDiffusionImg2ImgPipeline.from_single_file(
                str(settings.MODEL_PATH), torch_dtype=torch.float16
            ).to(self.device)

    def generate_text(self, prompt):
        self._load_pipelines()
        result = self.text_pipe(prompt)
        logger.debug("Text-to-image generation completed")
        return result.images[0]

    def generate_image(self, prompt, image):
        self._load_pipelines()
        result = self.image_pipe(prompt=prompt, image=image, strength=0.5)
        logger.debug("Image-to-image generation completed")
        return result.images[0]


diffusion_service = DiffusionService()
