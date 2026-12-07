# Enterprise AI Platform

A modular, local-first **FastAPI** AI backend combining **Multi-Tenant Retrieval-Augmented Generation (RAG)**, **Automated Web & RSS Crawling**, **Multimodal Visual Retrieval & Stable Diffusion Image Generation**, and a **Brand-Guidelines-Grounded Prompt Generation Engine**.

Built primarily around **Ollama** (local LLMs and embeddings), **PostgreSQL + `pgvector`**, **LangChain / LangSmith**, **Crawl4AI**, **CLIP**, and **Stable Diffusion**, the platform currently targets Indian banking knowledge bases (ICICI Bank, HDFC Bank, SBI, Canara Bank) and news aggregation (NDTV, IndiaToday).

---

## Table of Contents

- [Project Overview & Scope](#project-overview--scope)
- [High-Level Architecture](#high-level-architecture)
- [Repository Structure](#repository-structure)
- [Module Deep Dive](#module-deep-dive)
  - [1. Multi-Tenant RAG Engine (`app/modules/rag`)](#1-multi-tenant-rag-engine-appmodulesrag)
  - [2. Web & RSS Crawler (`app/modules/crawler`)](#2-web--rss-crawler-appmodulescrawler)
  - [3. Image Search & Generation (`app/modules/image_generation`)](#3-image-search--generation-appmodulesimage_generation)
  - [4. Prompt Generation Engine (`app/modules/prompt_generation`)](#4-prompt-generation-engine-appmodulesprompt_generation)
- [API Reference](#api-reference)
- [Configuration & Environment Variables](#configuration--environment-variables)
- [Data Assets, Ingestion Scripts, Tests & Notebooks](#data-assets-ingestion-scripts-tests--notebooks)
- [Running the Platform](#running-the-platform)
- [Current Status, Known Gaps & Roadmap](#current-status-known-gaps--roadmap)

---

## Project Overview & Scope

### What Is Implemented Today
1. **Intent-Routed Multi-Tenant RAG (`/api/v1/rag`)**: Automatically routes user queries to either general LLM chat or tenant-filtered `PGVector` similarity search across banking knowledge bases, with live chunk update support.
2. **Async Web & RSS Data Collection (`/api/v1/crawler`)**: Crawls configured bank product pages and news RSS feeds into cleaned Markdown files stored under `DATA_DIR`.
3. **Multimodal Card Search & Image Generation (`/api/v1/image`)**: Encodes text and reference card images using CLIP (`openai/clip-vit-base-patch32`), searches a local NumPy vector index, and generates images via Stable Diffusion (`txt2img` and similarity-guided `img2img`).
4. **Brand-Compliant Prompt Engineering (`/api/v1/prompt`)**: Uses a dedicated PostgreSQL/`PGVector` knowledge base (`ICICI_Group_Brand_Guidelines_Manual.pdf`) to expand user image requests into brand-grounded generation prompts.

### Planned Enterprise Scope (`PROJECT_SCOPE.md` & Repository Stubs)
Per [`PROJECT_SCOPE.md`](PROJECT_SCOPE.md) and placeholder files in the repository, the broader target vision includes:
- Production-grade multimodal ingestion supporting multiple simultaneous file uploads across structured and unstructured formats (PPT, Excel, PDFs, etc.).
- Dedicated agent, LLM, storage, and observability scaffolding under [`app/modules/agent/`](app/modules/agent/), [`app/infrastructure/`](app/infrastructure/), and [`app/observability/`](app/observability/).
- Full SDLC artifacts: PRD, HLD/LLD architecture documentation, and Dockerized deployment.

---

## High-Level Architecture

```mermaid
flowchart TB
    Client["Client / API Consumer"] --> FastAPI["FastAPI Gateway<br/>(app/main.py -> app/api/routes.py)"]

    FastAPI --> Health["/ & /health<br/>System Health"]
    FastAPI --> RAG["/api/v1/rag<br/>Multi-Tenant RAG"]
    FastAPI --> Crawler["/api/v1/crawler<br/>Web & RSS Crawler"]
    FastAPI --> Image["/api/v1/image<br/>Image Assistant"]
    FastAPI --> Prompt["/api/v1/prompt<br/>Prompt Engine"]

    subgraph RAG_Flow["RAG Pipeline"]
        RAG --> AIRouter["AI Router<br/>(Ollama llama3.1:latest)"]
        AIRouter -->|general_chat| GenChat["General Chat LLM"]
        AIRouter -->|single_bank / multi_bank| RAGRetriever["PGVector Retriever<br/>(tenant_id filter, k=3, score < 1.2)"]
        RAGRetriever --> MainPG[("PostgreSQL + pgvector<br/>POSTGRES_DB / VECTOR_COLLECTION")]
        RAGRetriever --> RAGChain["RAG Chain<br/>(Ollama OLLAMA_MODEL)"]
    end

    subgraph Crawler_Flow["Crawler & Ingestion Pipeline"]
        Crawler --> BankCrawl["Bank Crawler<br/>(Crawl4AI)"]
        Crawler --> NewsCrawl["News Crawler<br/>(feedparser + Crawl4AI)"]
        BankCrawl --> Cleaners["Markdown Cleaners"]
        NewsCrawl --> Cleaners
        Cleaners --> ScrapedData[("data/scraped/<br/>323 Markdown Files")]
        ScrapedData -->|scripts/ingest_scraped_data.py| MainPG
    end

    subgraph Image_Flow["Image Search & Generation Pipeline"]
        Image --> Intent["Keyword / File Intent Detector"]
        Intent -->|IMAGE_SEARCH| CLIPSearch["CLIP Text/Image Search"]
        CLIPSearch --> NumpyIdx[("CLIP Index<br/>icici_card.npy + metadata.json")]
        Intent -->|IMAGE_GENERATION| SD["DiffusionService<br/>(Stable Diffusion v1.5)"]
        CLIPSearch -.->|top-3 style context| SD
        SD --> GenOut[("data/generated/*.png")]
    end

    subgraph Prompt_Flow["Prompt Generation Pipeline"]
        Prompt --> PromptRet["PromptRetriever<br/>(top_k=10)"]
        PromptRet --> PromptPG[("PostgreSQL + pgvector<br/>PROMPT_DB_NAME / prompt_engine_documents")]
        PromptRet --> CtxBuild["ContextBuilder<br/>([SOURCE i] blocks)"]
        CtxBuild --> PromptGen["PromptGenerator<br/>(Ollama OLLAMA_MODEL)"]
    end

    FastAPI -.-> LangSmith["LangSmith Tracing"]
    FastAPI -.-> AppLog["Rotating Logger (app.log)"]
```

---

## Repository Structure

```text
enterprise-ai-platform/
├── app/
│   ├── main.py                              # Unified FastAPI application entry point
│   ├── rag_all_code.txt                     # Consolidated snapshot of RAG module code
│   ├── api/
│   │   ├── health.py                        # System endpoints: /, /health, /health/ready, /metrics
│   │   └── routes.py                        # Aggregates system + /api/v1 (/rag, /crawler, /image, /prompt) routers
│   ├── core/
│   │   ├── config.py                        # Unified Pydantic Settings (.env), paths & LangSmith env setup
│   │   ├── exceptions.py                    # Domain exceptions & global FastAPI error handlers
│   │   └── logger.py                        # Shared "app" console + RotatingFileHandler ("app.log")
│   ├── infrastructure/
│   │   ├── database/
│   │   │   ├── postgres.py                  # SQLAlchemy engines/sessions (POSTGRES_DB & PROMPT_DB_NAME)
│   │   │   └── vector_db/vector_store.py    # Unified PGVector registry (RAG + Prompt Engine) & chunk update
│   │   ├── llm/
│   │   │   └── ollama_client.py             # Shared ChatOllama & OllamaEmbeddings factories
│   │   └── storage/
│   │       └── file_storage.py              # Shared UTF-8 text & PIL image persistence helpers
│   ├── modules/
│   │   ├── agent/                           # Planned agent module (empty)
│   │   ├── crawler/                         # Crawl4AI + feedparser bank & news scrapers
│   │   ├── image_generation/                # CLIP visual index + Stable Diffusion pipelines
│   │   ├── prompt_generation/               # Brand-guided prompt engine
│   │   └── rag/                             # Multi-tenant RAG, AI router, PDF & MD ingestion
│   └── observability/
│       ├── context.py                       # ContextVar request_id & RequestIdFilter for logs
│       ├── metrics.py                       # Thread-safe request/latency metrics & DB readiness
│       ├── middleware.py                    # HTTP X-Request-ID & X-Process-Time-Ms middleware
│       └── tracing.py                       # Centralized LangSmith configure_tracing() & traceable
├── data/
│   ├── embeddings/                          # icici_card.npy & relative metadata.json
│   ├── generated/                           # Generated PNG outputs
│   ├── image_reference/                     # Reference card images (Hdfc_card/, icici_images/)
│   ├── knowledge_base/                      # Brand manuals (icici/ populated; hdfc/, sbi/ empty)
│   ├── scraped/
│   │   ├── banks/                           # HDFC_Bank (29), ICICI_Bank (141), SBI_BANK (1)
│   │   └── news/                            # IndiaToday (116), NDTV (36)
│   └── temp/                                # Temporary upload buffer during img2img requests
├── DOCS/                                    # Architecture notes, guides & notebooks/ directory
│   ├── 01_File_structure.md                 # Annotated # comment-style full project file tree
│   ├── 03_architecture_and_hld_lld.md       # System HLD, LLD, dependency rules & request lifecycle
│   ├── 04_modules.md                        # Deep dive into every module and file under app/modules/
│   ├── 05_Image_model_implementation.md     # CLIP visual index + Stable Diffusion txt2img/img2img guide
│   ├── 06_rag_and_ingestion_pipeline.md     # AI router, PGVector retrieval, ingestion & chunk editing
│   ├── 07_database_and_vector_store.md      # PostgreSQL/pgvector schemas, engines & collection design
│   ├── 08_api_reference_and_schemas.md      # Full HTTP endpoint contracts, Pydantic schemas & errors
│   ├── 09_observability_logging_and_tracing.md # Request-ID correlation, metrics, app.log & LangSmith
│   ├── 10_testing_and_deployment_docker.md  # Automated tests, manual scripts & Docker reference setup
│   └── MANUAL_TEST_QUESTIONS.md             # Dataset-grounded manual QA test playbook
├── scripts/
│   ├── ingest_scraped_data.py               # Idempotent CLI batch Markdown ingestion into PGVector
│   └── manual/                              # Manual live DB/LLM integration & inspection scripts
├── tests/                                   # Automated unit & API test suite (unittest / pytest)
├── PROJECT_SCOPE.md                         # Project scope & roadmap notes
├── README.md                                # Project documentation
├── requirements.txt                         # Project Python dependencies
├── test.ipynb                               # RAG exploration scratchpad
├── app.log                                  # Runtime log output
├── .env                                     # Local environment variables (gitignored)
├── .env.example                             # Environment variable template
└── .gitignore
```

---

## Module Deep Dive

### 1. Multi-Tenant RAG Engine (`app/modules/rag`)
- **Entry & API**: [`app/modules/rag/api.py`](app/modules/rag/api.py).
- **AI Query Router**: [`router/ai_router.py`](app/modules/rag/router/ai_router.py) uses [`get_chat_llm(temperature=0.0)`](app/infrastructure/llm/ollama_client.py) with `.with_structured_output(RouteResponse)` and [`router/router_prompt.py`](app/modules/rag/router/router_prompt.py) to classify incoming queries across supported banks (`icici`, `hdfc`, `sbi`, `canara`) or `general_chat`.
- **Execution Paths** ([`service.py`](app/modules/rag/service.py)):
  - `general_chat` -> Calls [`chat/general_chat.py`](app/modules/rag/chat/general_chat.py) directly without vector retrieval.
  - Bank queries -> Calls `retrieve_documents()` in [`retrieval/retriever.py`](app/modules/rag/retrieval/retriever.py), querying `PGVector` with `k=3`, filtering by `tenant_id` (`$in`), and keeping documents with distance `score < 1.2`.
  - Context is passed to [`generation/rag_chain.py`](app/modules/rag/generation/rag_chain.py) (`get_chat_llm(temperature=0.0)`) using `SYSTEM_PROMPT` from [`prompts/system_prompt.py`](app/modules/rag/prompts/system_prompt.py).
- **Embeddings**: [`embeddings/embeddings.py`](app/modules/rag/embeddings/embeddings.py) delegates to [`get_embeddings()`](app/infrastructure/llm/ollama_client.py).
- **Ingestion Pipelines**:
  - **Markdown**: [`ingestion/markdown_loader.py`](app/modules/rag/ingestion/markdown_loader.py) + [`ingestion/markdown_ingestion.py`](app/modules/rag/ingestion/markdown_ingestion.py) split text via [`ingestion/splitter.py`](app/modules/rag/ingestion/splitter.py) (`chunk_size=700`, `chunk_overlap=150`) and store chunks with `chunk_id`, `tenant_id`, `knowledge_base`, `company_name`, `document_type`, `location`, `source`, and `uploaded_at` metadata.
  - **PDF**: [`ingestion/loader.py`](app/modules/rag/ingestion/loader.py) (`PyPDFLoader`) + [`ingestion/pdf_ingestion.py`](app/modules/rag/ingestion/pdf_ingestion.py) (batched in groups of `32` chunks).
- **Chunk Editing**: `update_specific_chunk()` in [`vector_store.py`](app/infrastructure/database/vector_db/vector_store.py) preserves existing metadata, deletes the old vector ID, and re-inserts the updated document under the same `chunk_id`.
- **Additional Prompt Templates**: [`brand_prompt.py`](app/modules/rag/prompts/brand_prompt.py), [`compliance_prompt.py`](app/modules/rag/prompts/compliance_prompt.py), and [`product_prompt.py`](app/modules/rag/prompts/product_prompt.py) are defined for future multi-prompt composition.

### 2. Web & RSS Crawler (`app/modules/crawler`)
- **Orchestration**: [`pipeline.py`](app/modules/crawler/pipeline.py) and [`service.py`](app/modules/crawler/service.py) expose async runners for banks, news, or both concurrently via `asyncio.gather`.
- **Bank Crawler** ([`crawlers/bank_crawler.py`](app/modules/crawler/crawlers/bank_crawler.py)):
  - Scans configured homepages in [`configs/bank_config.py`](app/modules/crawler/configs/bank_config.py) (`ICICI Bank` at `https://www.icici.bank.in/`, `HDFC Bank` at `https://www.hdfc.bank.in/`).
  - Filters internal links against 21 banking keywords (`loan`, `interest-rate`, `fixed-deposit`, `credit-card`, `home-loan`, `nri`, etc.).
  - Crawls pages with Crawl4AI (`PruningContentFilter(threshold=0.45)`, `DefaultMarkdownGenerator`, `CacheMode.BYPASS`, and CSS selector exclusions in [`configs/crawler_config.py`](app/modules/crawler/configs/crawler_config.py)).
- **News Crawler** ([`crawlers/news_crawler.py`](app/modules/crawler/crawlers/news_crawler.py)):
  - Parses RSS feeds configured in [`configs/news_config.py`](app/modules/crawler/configs/news_config.py) (`NDTV`, `IndiaToday`) using `feedparser`, then extracts article bodies via Crawl4AI.
- **Cleaning & Storage**:
  - [`cleaners/bank_cleaner.py`](app/modules/crawler/cleaners/bank_cleaner.py) and [`cleaners/news_cleaner.py`](app/modules/crawler/cleaners/news_cleaner.py) strip image markdown, duplicate lines, cookie/footer sections, navigation links, CTA buttons, and sponsored/social blocks.
  - [`storage/markdown_storage.py`](app/modules/crawler/storage/markdown_storage.py) writes URL-prefixed `.md` files to `DATA_DIR/<folder>/<name>/` using URL-safe filenames from [`utils/file_utils.py`](app/modules/crawler/utils/file_utils.py).

### 3. Image Search & Generation (`app/modules/image_generation`)
- **Intent Routing**: [`services/intent.py`](app/modules/image_generation/services/intent.py) classifies requests as:
  - `IMAGE_GENERATION` if an image file is uploaded or query contains `generate`, `create`, `design`, `make`, `draw`.
  - `IMAGE_SEARCH` if query contains `search`, `find`, `show`, `similar`.
  - `CHAT` otherwise (delegates to the RAG `ask_question()` pipeline).
- **CLIP Service**: [`models/clip_model.py`](app/modules/image_generation/models/clip_model.py) provides a thread-safe lazy-loaded singleton around `openai/clip-vit-base-patch32` for L2-normalized image and text embeddings.
- **Visual Vector Index**: [`services/vector_index.py`](app/modules/image_generation/services/vector_index.py) scans `data/image_reference/` (`Hdfc_card/`, `icici_images/`), caches embeddings to [`data/embeddings/icici_card.npy`](data/embeddings/icici_card.npy) and [`metadata.json`](data/embeddings/metadata.json) (using portable relative paths), and performs dot-product similarity search via [`services/retrieval.py`](app/modules/image_generation/services/retrieval.py).
- **Stable Diffusion Service**: [`models/diffusion_model.py`](app/modules/image_generation/models/diffusion_model.py) provides a thread-safe lazy-loaded singleton wrapping `StableDiffusionPipeline` and `StableDiffusionImg2ImgPipeline` from `MODEL_PATH` (`torch.float16`).
- **Generation Flow** ([`services/image_generator.py`](app/modules/image_generation/services/image_generator.py)):
  - Text-only: runs `txt2img` directly and saves a UUID PNG to `data/generated/`.
  - Text + uploaded image: retrieves the top 3 visually similar reference cards via CLIP, injects their filenames into a `"premium banking card"` prompt, runs `img2img` (`strength=0.5`), and saves the output PNG.

### 4. Prompt Generation Engine (`app/modules/prompt_generation`)

- **Dedicated Vector Store Collection**:
  - [`app/infrastructure/database/postgres.py`](app/infrastructure/database/postgres.py) and [`app/infrastructure/database/vector_db/vector_store.py`](app/infrastructure/database/vector_db/vector_store.py) (`get_prompt_vector_store()`) connect to `PROMPT_DB_NAME` and manage the `PGVector` collection `"prompt_engine_documents"` using `get_embeddings()`.
- **Ingestion Pipeline**:
  - [`services/pdf_retriever.py`](app/modules/prompt_generation/services/pdf_retriever.py) extracts page-level text via PyMuPDF (`fitz`).
  - [`services/chunker.py`](app/modules/prompt_generation/services/chunker.py) splits pages into `DocumentChunk` records (`chunk_size=1200`, `chunk_overlap=20`).
  - [`services/vector_ingestion.py`](app/modules/prompt_generation/services/vector_ingestion.py) ingests brand guideline PDFs (such as [`ICICI_Group_Brand_Guidelines_Manual.pdf`](data/knowledge_base/icici/ICICI_Group_Brand_Guidelines_Manual.pdf)) with `document_type="brand_guidelines"` and `company="ICICI"`.
  - [`services/embedding_service.py`](app/modules/prompt_generation/services/embedding_service.py) delegates to [`get_embeddings()`](app/infrastructure/llm/ollama_client.py) for standalone chunk/query embedding tests.
- **Prompt Synthesis Pipeline** ([`api.py`](app/modules/prompt_generation/api.py) -> [`service.py`](app/modules/prompt_generation/service.py)):
  1. [`services/retriever.py`](app/modules/prompt_generation/services/retriever.py) retrieves the top `10` guideline chunks.
  2. [`services/context_builder.py`](app/modules/prompt_generation/services/context_builder.py) formats retrieved chunks into `[SOURCE i]` blocks with document name and page number.
  3. [`services/prompt_generator.py`](app/modules/prompt_generation/services/prompt_generator.py) invokes [`get_chat_llm(temperature=0.2)`](app/infrastructure/llm/ollama_client.py) to produce a grounded image-generation prompt.

---

## API Reference

All routes below are mounted by [`app/main.py`](app/main.py) via [`app/api/routes.py`](app/api/routes.py). Interactive Swagger docs are available at `/docs` when running.

| Method | Endpoint | Module | Request Body / Params | Description |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/` | System | — | Service identity, version, and docs URL |
| `GET` | `/health` | System | — | Liveness health check (`{"status": "healthy", ...}`) |
| `GET` | `/health/ready` | System | — | Readiness check for PostgreSQL DBs & `MODEL_PATH` (`200` / `503`) |
| `GET` | `/metrics` | System | — | In-memory request counts, errors, and avg latency per route |
| `GET` | `/api/v1/rag/home` | RAG | — | RAG module check (`{"message": "Enterprise Multi RAG running"}`) |
| `POST` | `/api/v1/rag/ask` | RAG | JSON: `{"question": "..."}` | Routes query (general chat vs. single/multi-bank RAG) and returns answer + retrieved chunk metadata |
| `POST` | `/api/v1/rag/update-chunk` | RAG | JSON: `{"chunk_id": "...", "new_text": "...", "metadata": {...}}` | Replaces an existing vector chunk by `chunk_id` while preserving/merging metadata |
| `POST` | `/api/v1/crawler/banks` | Crawler | — | Crawls configured bank sites (`ICICI Bank`, `HDFC Bank`) and saves cleaned Markdown |
| `POST` | `/api/v1/crawler/news` | Crawler | — | Crawls configured news RSS feeds (`NDTV`, `IndiaToday`) and saves cleaned Markdown |
| `POST` | `/api/v1/crawler/all` | Crawler | — | Runs bank and news crawlers concurrently |
| `POST` | `/api/v1/image/assistant` | Image Gen | Multipart Form: `query` (required), `image_file` (optional file) | Detects intent and runs CLIP search, txt2img, or reference-guided img2img |
| `POST` | `/api/v1/prompt` | Prompt Engine | JSON: `{"prompt": "..."}` | Retrieves brand guideline context and generates a detailed image-generation prompt |

### Example Requests

```bash
# Health check
curl "http://127.0.0.1:8000/health"

# Ask the multi-tenant RAG engine
curl -X POST "http://127.0.0.1:8000/api/v1/rag/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "Compare ICICI Bank and HDFC home loan interest rates."}'

# Generate a brand-grounded image prompt
curl -X POST "http://127.0.0.1:8000/api/v1/prompt" \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Design a premium ICICI debit card banner"}'

# Search or generate via the Image Assistant
curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" \
  -F "query=show similar ICICI coral credit card"
```

---

## Configuration & Environment Variables

Configuration is loaded from `.env` via [`app/core/config.py`](app/core/config.py) (`Settings`).

Create a `.env` file in the repository root with the following keys (no real secrets included):

```env
# Ollama Models
OLLAMA_MODEL=llama3.1:latest
EMBED_MODEL=nomic-embed-text

# PostgreSQL + PGVector (Main RAG DB)
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=enterprise_rag
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password
VECTOR_COLLECTION=enterprise_documents
DATABASE_URL=postgresql+psycopg2://postgres:your_password@localhost:5432/enterprise_rag

# PostgreSQL + PGVector (Prompt Generation Engine DB)
PROMPT_DB_NAME=prompt_engine

# Local Paths & Logging
MODEL_PATH=/path/to/stable-diffusion-v1-5.safetensors
DATA_DIR=E:/enterprise-ai-platform/data/scraped
LOG_LEVEL=INFO
LOG_FILE=app.log

# LangSmith / LangChain Tracing (Optional)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_ENDPOINT=https://api.smith.langchain.com
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_PROJECT=enterprise-ai-platform
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=your_langsmith_api_key
LANGSMITH_PROJECT=enterprise-ai-platform
```

---

## Data Assets, Ingestion Scripts, Tests & Notebooks

### Scraped Corpus & Knowledge Assets
- **`data/scraped/`** (`323` Markdown files):
  - `banks/ICICI_Bank`: `141` files
  - `banks/HDFC_Bank`: `29` files
  - `banks/SBI_BANK`: `1` file
  - `news/IndiaToday`: `116` files
  - `news/NDTV`: `36` files
- **`data/image_reference/`**: Card reference images under `Hdfc_card/` and `icici_images/`, pre-indexed into `data/embeddings/`.
- **`data/knowledge_base/icici/`**: Contains `ICICI_Group_Brand_Guidelines_Manual.pdf`.

### Batch Ingestion Scripts
- **Ingest scraped Markdown into RAG PGVector**:
  ```bash
  python -m scripts.ingest_scraped_data --dry-run
  python -m scripts.ingest_scraped_data
  ```
  Reads `DATA_DIR` and maps `ICICI_Bank`, `HDFC_Bank`, `SBI_BANK`, `IndiaToday`, and `NDTV` folders to `tenant_ids`, `company_name`, `knowledge_base`, `document_type`, and `location="India"` (skips already-ingested sources unless `--force` is passed).
- **Ingest ICICI Brand Guidelines PDF into Prompt Engine PGVector**:
  ```bash
  python -m scripts.manual.test_prompt_ingestion
  ```

### Automated & Manual Tests
- **Automated unit & API suite (`tests/`)** — Runs fast offline using in-memory mocks/stubs (compatible with both `unittest` and `pytest`):
  ```bash
  python -m unittest discover -s tests -v
  # or: pytest -v
  ```
  Covers [`test_api_routes.py`](tests/test_api_routes.py), [`test_core_config_and_logger.py`](tests/test_core_config_and_logger.py), [`test_rag_module.py`](tests/test_rag_module.py), [`test_crawler_module.py`](tests/test_crawler_module.py), and [`test_image_and_prompt_modules.py`](tests/test_image_and_prompt_modules.py).
- **Manual live-service scripts (`scripts/manual/`)**: `test_pdf_loader.py`, `test_chunker.py`, `text_embeddings.py`, `test_prompt_vector_store.py`, `test_prompt_ingestion.py`, `test_prompt_retriever.py`, `test_context_builder.py`, `test_prompt_generator.py`.
- **Manual API & QA Test Playbook**: See [`DOCS/MANUAL_TEST_QUESTIONS.md`](DOCS/MANUAL_TEST_QUESTIONS.md) for dataset-grounded questions, JSON payloads, and `curl` checks across all endpoints.
- **Learning & Architecture Guides (`DOCS/`)**:
  - [`01_File_structure.md`](DOCS/01_File_structure.md) — Annotated file & folder tree
  - [`03_architecture_and_hld_lld.md`](DOCS/03_architecture_and_hld_lld.md) — HLD, LLD & request lifecycle
  - [`04_modules.md`](DOCS/04_modules.md) — Module-by-module feature & file guide
  - [`05_Image_model_implementation.md`](DOCS/05_Image_model_implementation.md) — CLIP & Stable Diffusion pipeline
  - [`06_rag_and_ingestion_pipeline.md`](DOCS/06_rag_and_ingestion_pipeline.md) — RAG routing & document ingestion
  - [`07_database_and_vector_store.md`](DOCS/07_database_and_vector_store.md) — PostgreSQL & PGVector architecture
  - [`08_api_reference_and_schemas.md`](DOCS/08_api_reference_and_schemas.md) — Endpoints, schemas & error format
  - [`09_observability_logging_and_tracing.md`](DOCS/09_observability_logging_and_tracing.md) — Correlation IDs, metrics & LangSmith
  - [`10_testing_and_deployment_docker.md`](DOCS/10_testing_and_deployment_docker.md) — Testing & Docker reference guide

### Notebooks (`DOCS/notebooks/` & `test.ipynb`)
- [`DOCS/notebooks/rag.ipynb`](DOCS/notebooks/rag.ipynb) — Experimental RAG pipeline & routing notes
- [`DOCS/notebooks/01_crawler.ipynb`](DOCS/notebooks/01_crawler.ipynb) — Crawler experiments
- [`DOCS/notebooks/some_topics.ipynb`](DOCS/notebooks/some_topics.ipynb) & [`DOCS/notebooks/zz_questions.ipynb`](DOCS/notebooks/zz_questions.ipynb) — Architecture/project-structure reference notes
- [`DOCS/notebooks/vspagy_build.ipynb`](DOCS/notebooks/vspagy_build.ipynb) — Ideation notes for a personalized video outreach automation workflow (**VSPage**)
- [`DOCS/notebooks/02_image_generation.ipynb`](DOCS/notebooks/02_image_generation.ipynb) & [`DOCS/notebooks/prompt_generation.ipynb`](DOCS/notebooks/prompt_generation.ipynb) — Empty placeholders (`0` bytes)

---

## Running the Platform

### Prerequisites
1. **Python 3.11+** (or virtual environment `.venv`)
2. **PostgreSQL** with the **`pgvector`** extension enabled, with both `POSTGRES_DB` and `PROMPT_DB_NAME` databases created
3. **Ollama** running locally with `OLLAMA_MODEL` (e.g., `llama3.1:latest`) and `EMBED_MODEL` (e.g., `nomic-embed-text`) pulled
4. **Stable Diffusion checkpoint** (`.safetensors` single-file model) at `MODEL_PATH`
5. **Playwright / Crawl4AI browsers** initialized (required for `crawl4ai` scraping)

### Dependencies
Install dependencies from [`requirements.txt`](requirements.txt) and copy [`.env.example`](.env.example) to `.env`:
```bash
pip install -r requirements.txt
```

### Start the Unified API Server
```bash
uvicorn app.main:app --reload
```

---

## Current Status & Roadmap (Aligned with `PROJECT_SCOPE.md`)

1. Add a `Dockerfile` and `docker-compose.yml` (App + PostgreSQL/pgvector + Ollama).
2. Implement the planned agent module in `app/modules/agent/` and connect `brand_prompt.py`, `compliance_prompt.py`, and `product_prompt.py`.
3. Populate `data/knowledge_base/hdfc/` and `sbi/` with brand guidelines alongside `icici/`.
4. Add multi-format file upload support (PPT, Excel, PDF) and conversational memory, plus live integration CI workflows.
