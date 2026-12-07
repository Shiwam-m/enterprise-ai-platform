# Enterprise AI Platform — System Architecture (HLD & LLD)

This document explains both the **High-Level Design (HLD)** and **Low-Level Design (LLD)** of the Enterprise AI Platform, including how requests flow across layers and how dependencies are separated.

---

## 1. High-Level Design (HLD)

The platform uses a **Layered Modular Monolith** architecture inside a single FastAPI application (`app/main.py`):

- **API Layer (`app/api/`)**: Exposes HTTP endpoints (`/` system routes + `/api/v1/*` versioned module routes).
- **Observability & Core (`app/observability/`, `app/core/`)**: Cross-cutting concerns—configuration, logging, correlation IDs, metrics, LangSmith tracing, and global exception handling.
- **Feature Modules (`app/modules/`)**: Isolated business domains (`rag`, `crawler`, `image_generation`, `prompt_generation`, and planned `agent`).
- **Infrastructure Layer (`app/infrastructure/`)**: Shared adapters for external systems (PostgreSQL, PGVector, Ollama LLMs/embeddings, file storage).
- **Data Layer (`data/`)**: Mutable runtime outputs, precomputed CLIP embeddings, card reference images, PDF brand manuals, and scraped Markdown corpus.

```mermaid
flowchart TB
    Client["Client (Swagger / curl / Frontend)"] --> Middleware["Observability Middleware\n(X-Request-ID + Latency + Metrics)"]
    Middleware --> Gateway["FastAPI Router Gateway\n(app/api/routes.py)"]

    Gateway --> Sys["System Routes\n/, /health, /health/ready, /metrics"]
    Gateway --> V1["/api/v1 Prefix"]

    V1 --> RAG["rag Module"]
    V1 --> Crawler["crawler Module"]
    V1 --> Image["image_generation Module"]
    V1 --> Prompt["prompt_generation Module"]

    RAG --> Infra["app/infrastructure\n(postgres.py, vector_store.py, ollama_client.py, file_storage.py)"]
    Crawler --> Infra
    Image --> Infra
    Prompt --> Infra

    Infra --> PGMain[("PostgreSQL + pgvector\nPOSTGRES_DB")]
    Infra --> PGPrompt[("PostgreSQL + pgvector\nPROMPT_DB_NAME")]
    Infra --> Ollama["Local Ollama Runtime\n(OLLAMA_MODEL + EMBED_MODEL)"]
    Infra --> DataDir[("data/ Storage\nscraped, embeddings, generated, knowledge_base")]

    Core["app/core\n(config.py, logger.py, exceptions.py)"] -.-> Gateway
    Core -.-> RAG
    Core -.-> Crawler
    Core -.-> Image
    Core -.-> Prompt
    Core -.-> Infra
```

---

## 2. Low-Level Design (LLD)

### Dependency Rules
1. **Top-down imports**: `api` -> `modules` -> `infrastructure` -> `core`.
2. **No inverted dependencies**: `infrastructure/` never imports from `modules/` (for example, `vector_store.py` imports `get_embeddings` from `app/infrastructure/llm/ollama_client.py`, not from `modules/rag`).
3. **One configuration source**: Every folder path, DB URL, model name, and log level comes from `settings` in `app/core/config.py`.
4. **Cross-module delegation happens at the service layer**: When `image_generation/service.py` handles `Intent.CHAT`, it calls `ask_question()` in `rag/service.py` instead of duplicating RAG logic.

### Request Lifecycle (`sequenceDiagram`)

```mermaid
sequenceDiagram
    autonumber
    participant C as Client
    participant MW as Observability Middleware
    participant EH as Exception Handler
    participant R as API Router (/api/v1)
    participant S as Module Service
    participant I as Infrastructure (LLM / PGVector)

    C->>MW: HTTP Request (optional X-Request-ID)
    MW->>MW: Generate/set request_id_var + start timer
    MW->>R: Forward request
    R->>S: Validate Pydantic schema & call service
    alt Normal execution
        S->>I: Query PGVector / Invoke Ollama / Run Model
        I-->>S: Domain result
        S-->>R: Response dict or Pydantic model
        R-->>MW: HTTP 200 JSON
    else AppBaseError (e.g., NotFoundError 404 / ValidationError 400)
        S-->>EH: Raise AppBaseError
        EH-->>MW: Structured JSON {"error", "detail"}
    else Unhandled Exception
        S-->>EH: Raise unexpected Exception
        EH->>EH: Log full traceback to app.log
        EH-->>MW: Safe HTTP 500 JSON (no traceback leaked)
    end
    MW->>MW: Record route metrics + log duration
    MW-->>C: HTTP Response + X-Request-ID + X-Process-Time-Ms
```

---

## 3. Startup Sequence (`app/main.py`)

When `uvicorn app.main:app` boots:
1. `setup_logger("app")` initializes console + rotating `app.log` handlers with `RequestIdFilter`.
2. `configure_tracing()` applies `LANGCHAIN_TRACING_V2` / `LANGSMITH_*` settings.
3. `settings.ensure_storage_dirs()` guarantees `data/{image_reference,generated,temp,embeddings,knowledge_base}` exist.
4. `FastAPI(...)` is instantiated and wired with `register_observability_middleware(app)`, `register_exception_handlers(app)`, and `router`.
5. Heavy ML models (`CLIPService`, `DiffusionService`) stay unloaded until the first request needs them, keeping startup fast.
