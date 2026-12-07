from pathlib import Path
from pydantic import ConfigDict, field_validator
from pydantic_settings import BaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    # Models
    OLLAMA_MODEL: str
    EMBED_MODEL: str
    MODEL_PATH: Path | None = None

    # PostgreSQL / PGVector
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    PROMPT_DB_NAME: str
    VECTOR_COLLECTION: str

    # Data & Logging
    DATA_DIR: Path = PROJECT_ROOT / "data" / "scraped"
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "app.log"

    # LangSmith / LangChain Tracing
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_ENDPOINT: str | None = None
    LANGCHAIN_API_KEY: str | None = None
    LANGCHAIN_PROJECT: str | None = None

    model_config = ConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        extra="ignore",
    )

    @field_validator("MODEL_PATH", mode="before")
    @classmethod
    def _empty_path_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("DATA_DIR", mode="before")
    @classmethod
    def _default_data_dir(cls, value):
        if value is None or (isinstance(value, str) and not value.strip()):
            return PROJECT_ROOT / "data" / "scraped"
        return value

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg2://"
            f"{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:"
            f"{self.POSTGRES_PORT}/"
            f"{self.POSTGRES_DB}"
        )

    @property
    def PROMPT_DATABASE_URL(self) -> str:
        return (
            f"postgresql+psycopg2://"
            f"{self.POSTGRES_USER}:"
            f"{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:"
            f"{self.POSTGRES_PORT}/"
            f"{self.PROMPT_DB_NAME}"
        )

    @property
    def STORAGE_DIR(self) -> Path:
        return PROJECT_ROOT / "data"

    @property
    def REFERENCE_IMAGE_DIR(self) -> Path:
        return self.STORAGE_DIR / "image_reference"

    @property
    def GENERATED_DIR(self) -> Path:
        return self.STORAGE_DIR / "generated"

    @property
    def TEMP_DIR(self) -> Path:
        return self.STORAGE_DIR / "temp"

    @property
    def EMBEDDING_DIR(self) -> Path:
        return self.STORAGE_DIR / "embeddings"

    @property
    def KNOWLEDGE_BASE_DIR(self) -> Path:
        return self.STORAGE_DIR / "knowledge_base"

    def ensure_storage_dirs(self) -> None:
        for folder in (
            self.STORAGE_DIR,
            self.REFERENCE_IMAGE_DIR,
            self.GENERATED_DIR,
            self.TEMP_DIR,
            self.EMBEDDING_DIR,
            self.KNOWLEDGE_BASE_DIR,
        ):
            folder.mkdir(parents=True, exist_ok=True)


settings = Settings()
