from app.core.config import settings
from app.infrastructure.storage.file_storage import save_image_file


def save_image(image):
    return save_image_file(settings.GENERATED_DIR, image)
