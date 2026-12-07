from pathlib import Path
import unittest

from app.core.config import PROJECT_ROOT, Settings, settings
from app.core.logger import get_logger


class TestCoreConfigAndLogger(unittest.TestCase):
    def test_settings_empty_model_path_and_default_data_dir(self) -> None:
        cfg = Settings(_env_file=".env", MODEL_PATH="", DATA_DIR="")
        self.assertIsNone(cfg.MODEL_PATH)
        self.assertEqual(cfg.DATA_DIR, PROJECT_ROOT / "data" / "scraped")

    def test_storage_paths_live_under_top_level_data(self) -> None:
        self.assertEqual(settings.STORAGE_DIR, PROJECT_ROOT / "data")
        self.assertEqual(settings.REFERENCE_IMAGE_DIR, PROJECT_ROOT / "data" / "image_reference")
        self.assertEqual(settings.GENERATED_DIR, PROJECT_ROOT / "data" / "generated")
        self.assertEqual(settings.TEMP_DIR, PROJECT_ROOT / "data" / "temp")
        self.assertEqual(settings.EMBEDDING_DIR, PROJECT_ROOT / "data" / "embeddings")
        self.assertEqual(settings.KNOWLEDGE_BASE_DIR, PROJECT_ROOT / "data" / "knowledge_base")

    def test_database_urls_and_logger_hierarchy(self) -> None:
        self.assertIn(settings.POSTGRES_DB, settings.DATABASE_URL)
        self.assertIn(settings.PROMPT_DB_NAME, settings.PROMPT_DATABASE_URL)

        mod_logger = get_logger("app.modules.test_unit")
        self.assertEqual(mod_logger.parent.name, "app")
        self.assertGreaterEqual(len(mod_logger.parent.handlers), 2)

    def test_env_example_covers_all_settings_keys(self) -> None:
        env_example = Path(PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
        keys = set()
        for line in env_example.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                keys.add(line.split("=", 1)[0].strip())

        expected_fields = set(Settings.model_fields.keys())
        self.assertTrue(expected_fields.issubset(keys), f"Missing keys: {expected_fields - keys}")


if __name__ == "__main__":
    unittest.main()
