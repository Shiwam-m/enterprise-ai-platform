from fastapi import APIRouter
from app.core.exceptions import NotFoundError
from app.core.logger import get_logger
from app.observability.tracing import traceable
from app.modules.rag.service import ask_question
from app.infrastructure.database.vector_db.vector_store import update_specific_chunk
from app.modules.rag.schemas import QueryRequest, UpdateChunkRequest


logger = get_logger(__name__)
router = APIRouter(prefix="/rag", tags=["Rag"])


@router.get("/home")
def home():
    return {"message": "Enterprise Multi RAG running"}


@router.post("/ask")
@traceable(run_type="chain", name="api_request")
def ask(payload: QueryRequest):
    logger.info("Received /rag/ask request")
    response = ask_question(
        question=payload.question,
    )
    logger.debug("RAG /ask response generated (keys=%s)", list(response.keys()) if isinstance(response, dict) else type(response).__name__)
    return response


@router.post("/update-chunk")
def update_chunk(payload: UpdateChunkRequest):
    try:
        success = update_specific_chunk(
            chunk_id=payload.chunk_id,
            new_text=payload.new_text,
            existing_metadata=payload.metadata,
        )
        if success:
            return {"message": f"Chunk {payload.chunk_id} updated successfully"}
    except ValueError as exc:
        raise NotFoundError(str(exc)) from exc
