import json
import os
from pathlib import Path
import numpy as np
from PIL import Image
from app.core.config import settings
from app.core.logger import get_logger
from app.modules.image_generation.models.clip_model import clip_service

logger = get_logger(__name__)


class ImageVectorIndex:
    """In-memory CLIP vector index backed by .npy embeddings and relative metadata paths."""

    def __init__(self):
        settings.EMBEDDING_DIR.mkdir(parents=True, exist_ok=True)

        self.embedding_file = settings.EMBEDDING_DIR / "icici_card.npy"
        self.metadata_file = settings.EMBEDDING_DIR / "metadata.json"
        self.embeddings = None
        self.metadata = None
        self.load()

    def load(self):
        if os.path.exists(self.embedding_file) and os.path.exists(self.metadata_file):
            self.embeddings = np.load(self.embedding_file)
            with open(self.metadata_file, encoding="utf-8") as f:
                self.metadata = json.load(f)
            logger.info("Loaded %d CLIP image embeddings from %s", len(self.metadata), self.embedding_file)
        else:
            self.create()

    def create(self):
        images = []
        for file in sorted(settings.REFERENCE_IMAGE_DIR.rglob("*")):
            if file.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]:
                images.append(file)

        if not images:
            self.embeddings = np.empty((0, 0), dtype=np.float32)
            self.metadata = []
            logger.warning("No reference images found in %s", settings.REFERENCE_IMAGE_DIR)
            return

        embeddings = []
        metadata = []

        for idx, path in enumerate(images):
            img = Image.open(path).convert("RGB")
            emb = clip_service.encode_image(img)
            embeddings.append(emb)
            rel_path = path.relative_to(settings.REFERENCE_IMAGE_DIR).as_posix()
            metadata.append({
                "idx": idx,
                "image_path": rel_path,
            })

        self.embeddings = np.vstack(embeddings).astype(np.float32)
        self.metadata = metadata

        np.save(self.embedding_file, self.embeddings)

        with open(self.metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
        logger.info("Created %d CLIP image embeddings at %s", len(metadata), self.embedding_file)

    @staticmethod
    def _resolve_image_path(stored_path: str) -> str:
        candidate = Path(stored_path)
        if candidate.is_absolute() and candidate.exists():
            return str(candidate)
        return str((settings.REFERENCE_IMAGE_DIR / stored_path).resolve())

    def search(self, embedding, top_k=5):
        if self.embeddings is None or len(self.embeddings) == 0 or not self.metadata:
            return []
        scores = self.embeddings @ embedding
        indexes = np.argsort(scores)[::-1][:top_k]
        result = []

        for idx in indexes:
            resolved = self._resolve_image_path(self.metadata[idx]["image_path"])
            result.append({"image": resolved, "score": float(scores[idx])})
        return result


image_index = ImageVectorIndex()
