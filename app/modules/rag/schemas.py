from pydantic import BaseModel, Field, field_validator


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)

    @field_validator("question")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("question must not be empty or whitespace")
        return cleaned


class UpdateChunkRequest(BaseModel):
    chunk_id: str = Field(..., min_length=1)
    new_text: str = Field(..., min_length=1)
    metadata: dict | None = None

    @field_validator("chunk_id", "new_text")
    @classmethod
    def _strip_required_fields(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("field must not be empty or whitespace")
        return cleaned
