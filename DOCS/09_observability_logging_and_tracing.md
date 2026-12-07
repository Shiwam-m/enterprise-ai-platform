# Observability: Logging, Correlation IDs, Metrics & LangSmith Tracing

This guide explains how `app/observability/` and `app/core/logger.py` give you full visibility into every API request, module call, and AI pipeline step.

---

## 1. How Request Correlation Works (`sequenceDiagram`)

```mermaid
sequenceDiagram
    autonumber
    participant Client
    participant MW as observability/middleware.py
    participant Ctx as observability/context.py
    participant Log as core/logger.py + app.log
    participant Mod as Module Service (@traceable)
    participant LS as LangSmith Cloud

    Client->>MW: Request (with or without X-Request-ID)
    MW->>Ctx: request_id_var.set(req_id)
    MW->>Mod: Call route handler
    Mod->>Log: logger.info("...")
    Log->>Ctx: RequestIdFilter reads request_id_var
    Log-->>Log: Write "... | [req=abc123def456] | ..." to console & app.log
    Mod--)LS: Send @traceable spans (when LANGCHAIN_TRACING_V2=true)
    Mod-->>MW: Return response
    MW->>MW: Record count & latency in metrics_registry
    MW->>Ctx: request_id_var.reset(token)
    MW-->>Client: Response + X-Request-ID + X-Process-Time-Ms
```

---

## 2. Components Under `app/observability/`

- **`context.py`**: Holds `request_id_var: ContextVar[str]` (default `"-"`) and `RequestIdFilter` so async/threaded logs automatically carry `[req=<id>]`.
- **`middleware.py`**: `register_observability_middleware(app)` wraps every HTTP call:
  - Echoes incoming `X-Request-ID` or generates a 12-character hex ID.
  - Adds `X-Request-ID` and `X-Process-Time-Ms` headers to every response.
  - Logs `METHOD PATH -> STATUS (XX.XXms)`.
- **`metrics.py`**:
  - `MetricsRegistry` (`metrics_registry`): Thread-safe counters (`total_requests`, `total_errors`, per-route `count`, `errors`, `avg_latency_ms`) exposed via `GET /metrics`.
  - `check_readiness()`: Pings `engine` and `prompt_engine` (`SELECT 1`) and verifies `settings.MODEL_PATH`, exposed via `GET /health/ready`.
- **`tracing.py`**: `configure_tracing()` sets `LANGCHAIN_TRACING_V2`, `LANGSMITH_TRACING`, endpoint, API key, and project from `settings`, and re-exports `@traceable`.

---

## 3. Logging Setup (`app/core/logger.py`)

- **Shared `"app"` Hierarchy**: `setup_logger("app")` attaches two handlers to the `"app"` parent logger:
  1. `StreamHandler` (console output)
  2. `RotatingFileHandler` (`settings.LOG_FILE`, `5 MB` max per file, `5` backups, UTF-8)
- **Usage in Code**: Every file under `app/` calls `logger = get_logger(__name__)`. CLI scripts outside `app/` use `get_logger("app.scripts.<name>")` so their logs also appear in `app.log`.
- **Log Format**:
  ```text
  2026-12-07 16:12:55,278 | app.modules.prompt_generation.api | INFO | [req=7690ae4318a0] | Received /prompt request
  ```

---

## 4. LangSmith `@traceable` Span Coverage

| Layer | Traced Functions |
| :--- | :--- |
| **RAG** | `api.ask`, `service.ask_question`, `ai_router.detect_route`, `general_chat`, `retriever.retrieve_documents`, `loader.load_pdf`, `splitter.get_text_splitter`, `pdf_ingestion.ingest_pdf`, `markdown_ingestion.ingest_markdown` |
| **Crawler** | `CrawlerService.{crawl_all,crawl_banks,crawl_news}`, `bank_crawler.collect_bank_data`, `news_crawler.collect_news_data` |
| **Image Gen** | `ImageGenerationService.process_request`, `retrieval.{search_text,search_image}`, `image_generator.{generate_text_image,generate_from_image}` |
| **Prompt Gen** | `api.generate_prompt` / `service.generate_prompt`, `PromptRetriever.retrieve`, `ContextBuilder.build`, `PromptGenerator.generate`, `VectorIngestionService.ingest_pdf` |
| **Infrastructure** | `ollama_client.get_embeddings`, `vector_store.{get_vector_store,update_specific_chunk}` |
