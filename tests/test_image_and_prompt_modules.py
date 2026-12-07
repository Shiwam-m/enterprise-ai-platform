import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import PropertyMock, patch
import numpy as np
from langchain_core.documents import Document

from tests._stubs import SD_LOAD_CALLS, install_test_stubs

install_test_stubs()

from fastapi.testclient import TestClient  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.exceptions import ConfigurationError  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.image_generation.models.diffusion_model import diffusion_service  # noqa: E402
from app.modules.image_generation.services.intent import Intent, detect_intent  # noqa: E402
from app.modules.image_generation.services.vector_index import image_index  # noqa: E402
import app.modules.image_generation.service as img_svc  # noqa: E402
from app.modules.prompt_generation.services.chunker import DocumentChunker  # noqa: E402
from app.modules.prompt_generation.services.context_builder import context_builder  # noqa: E402
import app.modules.prompt_generation.service as prompt_svc  # noqa: E402


class TestImageAndPromptModules(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_intent_detection(self) -> None:
        self.assertEqual(detect_intent("Create a luxury banking card"), Intent.IMAGE_GENERATION)
        self.assertEqual(detect_intent("Show similar coral cards"), Intent.IMAGE_SEARCH)
        self.assertEqual(detect_intent("What is my account limit?"), Intent.CHAT)
        self.assertEqual(detect_intent("Hello", has_image=True), Intent.IMAGE_GENERATION)

    def test_diffusion_lazy_loading_and_missing_model_path(self) -> None:
        self.assertEqual(len(SD_LOAD_CALLS), 0)
        with patch.object(settings, "MODEL_PATH", None):
            with patch.object(diffusion_service, "text_pipe", None), patch.object(
                diffusion_service, "image_pipe", None
            ):
                with self.assertRaises(ConfigurationError):
                    diffusion_service.generate_text("test prompt")

    def test_vector_index_portable_metadata_and_search(self) -> None:
        meta = json.loads((settings.EMBEDDING_DIR / "metadata.json").read_text(encoding="utf-8"))
        arr = np.load(settings.EMBEDDING_DIR / "icici_card.npy")
        self.assertEqual(len(meta), arr.shape[0])
        for item in meta:
            self.assertFalse(Path(item["image_path"]).is_absolute())

        results = image_index.search(arr[0], top_k=3)
        self.assertEqual(len(results), 3)
        self.assertTrue(Path(results[0]["image"]).exists())

    def test_document_chunker_and_context_builder(self) -> None:
        with self.assertRaises(ValueError):
            DocumentChunker(chunk_size=0)
        with self.assertRaises(ValueError):
            DocumentChunker(chunk_size=100, chunk_overlap=100)

        chunker = DocumentChunker(chunk_size=10, chunk_overlap=2)
        chunks = chunker.split("ABCDEFGHIJKLMNOP", page_number=3)
        self.assertGreaterEqual(len(chunks), 2)
        self.assertEqual(chunks[0].page_number, 3)

        ctx = context_builder.build(
            [Document(page_content="Brand Blue", metadata={"source": "manual.pdf", "page_number": 5})]
        )
        self.assertIn("[SOURCE 1]", ctx)
        self.assertIn("Document: manual.pdf", ctx)
        self.assertIn("Page: 5", ctx)

    def test_prompt_and_image_chat_endpoints(self) -> None:
        fake_doc = Document(page_content="ICICI Blue RGB 5,60,109", metadata={"source": "brand.pdf", "page_number": 16})
        with (
            patch.object(prompt_svc.prompt_retriever, "retrieve", return_value=[fake_doc]),
            patch.object(prompt_svc.prompt_generator, "generate", return_value="Blue corporate banner"),
        ):
            r_prompt = self.client.post("/api/v1/prompt", json={"prompt": "ICICI banner"})
            self.assertEqual(r_prompt.status_code, 200)
            self.assertEqual(r_prompt.json()["final_prompt"], "Blue corporate banner")

        with patch.object(img_svc, "ask_question", return_value={"route": "General Chat", "response": "Hi"}):
            r_chat = self.client.post("/api/v1/image/assistant", data={"query": "hello"})
            self.assertEqual(r_chat.status_code, 200)
            self.assertEqual(r_chat.json()["intent"], "chat")
            self.assertEqual(r_chat.json()["response"], "Hi")

    def test_upload_sanitization_cleanup_and_empty_index(self) -> None:
        from app.modules.image_generation.services.vector_index import ImageVectorIndex

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            with (
                patch.object(type(settings), "TEMP_DIR", new_callable=PropertyMock, return_value=tmp_path),
                patch.object(img_svc, "generate_from_image", side_effect=RuntimeError("boom")) as mock_gen,
            ):
                no_raise_client = TestClient(app, raise_server_exceptions=False)
                r_err = no_raise_client.post(
                    "/api/v1/image/assistant",
                    data={"query": "design card"},
                    files={"image_file": ("../../evil.png", io.BytesIO(b"fake"), "image/png")},
                )
                self.assertEqual(r_err.status_code, 500)
                used_path = mock_gen.call_args.args[0]
                self.assertEqual(used_path.parent, tmp_path)
                self.assertTrue(used_path.name.endswith("_evil.png"))
                self.assertEqual(list(tmp_path.iterdir()), [])

        r_bad_ext = self.client.post(
            "/api/v1/image/assistant",
            data={"query": "design card"},
            files={"image_file": ("payload.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
        )
        self.assertEqual(r_bad_ext.status_code, 400)
        self.assertEqual(r_bad_ext.json()["error"], "validation_error")

        with tempfile.TemporaryDirectory() as empty_dir:
            empty_root = Path(empty_dir)
            with (
                patch.object(type(settings), "EMBEDDING_DIR", new_callable=PropertyMock, return_value=empty_root / "emb"),
                patch.object(type(settings), "REFERENCE_IMAGE_DIR", new_callable=PropertyMock, return_value=empty_root / "refs"),
            ):
                (empty_root / "refs").mkdir(parents=True, exist_ok=True)
                idx = ImageVectorIndex()
                self.assertEqual(idx.search(np.zeros(4, dtype=np.float32), top_k=3), [])


if __name__ == "__main__":
    unittest.main()
