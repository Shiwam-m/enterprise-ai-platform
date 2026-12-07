# API Reference & Schemas

Interactive OpenAPI documentation is available at **`/docs`** (Swagger UI) and **`/redoc`** whenever the server is running (`uvicorn app.main:app --reload`).

---

## 1. Endpoint Map

```mermaid
flowchart LR
    Base["http://127.0.0.1:8000"] --> Sys["System (Unversioned)\nGET /\nGET /health\nGET /health/ready\nGET /metrics"]
    Base --> V1["/api/v1"]

    V1 --> RAG["/rag\nGET /home\nPOST /ask\nPOST /update-chunk"]
    V1 --> Crawl["/crawler\nPOST /banks\nPOST /news\nPOST /all"]
    V1 --> Img["/image\nPOST /assistant"]
    V1 --> Prompt["/prompt\nPOST /"]
```

---

## 2. System Endpoints (`app/api/health.py`)

### `GET /`
Returns service identity and Swagger URL:
```json
{
  "service": "Enterprise AI Platform",
  "version": "1.0.0",
  "status": "running",
  "docs_url": "/docs"
}
```

### `GET /health`
Lightweight liveness check:
```json
{
  "status": "healthy",
  "service": "Enterprise AI Platform",
  "version": "1.0.0"
}
```

### `GET /health/ready`
Checks connectivity to both PostgreSQL databases (`SELECT 1` on `engine` and `prompt_engine`) and checks whether `MODEL_PATH` exists on disk. Returns `200` (`status: "ready"`) or `503` (`status: "degraded"`).

### `GET /metrics`
Returns in-memory request counts, `5xx` error counts, and average latency (`ms`) per route.

---

## 3. RAG Endpoints (`app/modules/rag/api.py`, `schemas.py`)

### `GET /api/v1/rag/home`
Returns `{"message": "Enterprise Multi RAG running"}`.

### `POST /api/v1/rag/ask`
- **Request (`QueryRequest`)**: `{"question": "What are ICICI Bank FD rates?"}` (`min_length=1`, whitespace-trimmed)
- **Response (`general_chat`)**:
  ```json
  {
    "route": "General Chat",
    "response": "..."
  }
  ```
- **Response (bank RAG with docs)**:
  ```json
  {
    "route": "single_bank",
    "tenant_ids": ["icici"],
    "documents_retrieved": 3,
    "response": "...",
    "retrieved_chunks": [
      {"chunk_id": "...", "snippet": "..."}
    ]
  }
  ```

### `POST /api/v1/rag/update-chunk`
- **Request (`UpdateChunkRequest`)**:
  ```json
  {
    "chunk_id": "uuid-of-existing-chunk",
    "new_text": "Updated chunk text...",
    "metadata": {"verified": true}
  }
  ```
- **Response (`200`)**: `{"message": "Chunk <chunk_id> updated successfully"}`
- **Response (`404`)**: `{"error": "not_found", "detail": "Chunk ID '...' does not exist in database."}`

---

## 4. Crawler Endpoints (`app/modules/crawler/api.py`)

| Method | Path | Response |
| :--- | :--- | :--- |
| `POST` | `/api/v1/crawler/banks` | `{"status": "success", "message": "Bank crawler completed."}` |
| `POST` | `/api/v1/crawler/news` | `{"status": "success", "message": "News crawler completed."}` |
| `POST` | `/api/v1/crawler/all` | `{"status": "success", "message": "All crawlers completed."}` |

---

## 5. Image Assistant (`app/modules/image_generation/api.py`)

### `POST /api/v1/image/assistant`
- **Content-Type**: `multipart/form-data`
- **Form Fields**: `query: str` (required), `image_file: UploadFile` (optional)
- **Responses by Detected Intent**:
  - `IMAGE_SEARCH`: `{"intent": "image_search", "results": [{"image": "...", "score": 0.91}, ...]}`
  - `IMAGE_GENERATION`: `{"intent": "image_generation", "image": "data/generated/<uuid>.png"}`
  - `CHAT`: `{"intent": "chat", ...}` (delegated to `rag.service.ask_question(query)`)

*(Note: `app/modules/image_generation/schemas.py` also defines `SearchRequest(query: str, top_k: int = 5)`.)*

---

## 6. Prompt Generation (`app/modules/prompt_generation/api.py`, `schema.py`)

### `POST /api/v1/prompt`
- **Request (`PromptRequest`)**: `{"prompt": "Design an ICICI Bank debit card banner"}` (`min_length=1`)
- **Response (`PromptResponse`)**:
  ```json
  {
    "user_prompt": "Design an ICICI Bank debit card banner",
    "retrieved_context": "[SOURCE 1]\nDocument: ICICI_Group_Brand_Guidelines_Manual.pdf\nPage: 16\nContent:\n...",
    "final_prompt": "..."
  }
  ```

---

## 7. Global Error Format (`app/core/exceptions.py`)

All custom `AppBaseError` subclasses and unhandled exceptions return structured JSON (never raw Python tracebacks):

| Exception Class | HTTP Status | JSON `error` Code |
| :--- | :--- | :--- |
| `ValidationError` | `400` | `"validation_error"` |
| `NotFoundError` | `404` | `"not_found"` |
| `ConfigurationError` | `500` | `"configuration_error"` |
| Unhandled `Exception` | `500` | `"internal_server_error"` |
| `ExternalServiceError` | `502` | `"external_service_error"` |
