from pathlib import Path
import uuid


def save_text_file(directory: Path | str, filename: str, content: str) -> Path:
    """Write UTF-8 text content into directory/filename, creating parents if needed."""
    target_dir = Path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / filename
    file_path.write_text(content, encoding="utf-8")
    return file_path


def save_image_file(directory: Path | str, image, extension: str = "png") -> str:
    """Save a PIL image with a UUID filename inside directory and return its path."""
    target_dir = Path(directory)
    target_dir.mkdir(parents=True, exist_ok=True)
    file_path = target_dir / f"{uuid.uuid4()}.{extension}"
    image.save(file_path)
    return str(file_path)
