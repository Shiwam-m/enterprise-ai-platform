import os
from app.core.config import settings
from app.core.logger import get_logger
from app.infrastructure.storage.file_storage import save_text_file
from app.modules.crawler.utils.file_utils import get_safe_filename

logger = get_logger(__name__)


def save_markdown(folder, name, url, content):
    save_dir = os.path.join(str(settings.DATA_DIR), folder, name.replace(" ", "_"))
    file_name = get_safe_filename(url)
    full_content = f"URL: {url}\n\n{content}"
    file_path = save_text_file(save_dir, file_name, full_content)
    logger.info("Saved markdown file: %s", file_path)
