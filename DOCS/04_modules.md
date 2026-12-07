# Enterprise AI Platform — Modules Deep Dive (`app/modules/`)

Every business feature in this project lives inside **`app/modules/`**. Each module follows a clean layered structure:
- **`api.py`** — Defines the HTTP routes (FastAPI `APIRouter`)
- **`schemas.py` / `schema.py`** — Defines Pydantic request/response data validation models
- **`service.py`** — Coordinates the workflow for that module
- **Subfolders (`services/`, `models/`, `crawlers/`, `router/`, etc.)** — Hold focused, single-purpose components

---

## Overview of All Modules

| Module Folder | API Prefix | Core Responsibility |
| :--- | :--- | :--- |
| `rag/` | `/api/v1/rag` | Multi-tenant Q&A over banking & news documents + general chat routing |
| `crawler/` | `/api/v1/crawler` | Automated async scraping of bank websites and news RSS feeds into Markdown |
| `image_generation/` | `/api/v1/image` | CLIP visual card search + Stable Diffusion text-to-image & image-to-image |
| `prompt_generation/` | `/api/v1/prompt` | Retrieves ICICI brand rules from PDFs to craft compliant image prompts |
| `agent/` | *(planned)* | Empty placeholder reserved for future multi-step AI agent workflows |

---

## 1. `app/modules/rag/` — Multi-Tenant Banking & News RAG

### What It Does & Main Features
1. **Smart AI Query Routing**: Automatically decides if a user question is general knowledge (`general_chat`), about one bank (`single_bank`), or comparing multiple banks (`multi_bank`).
2. **Multi-Tenant Vector Filtering**: Searches `PGVector` filtered by `tenant_id` (e.g., `icici`, `hdfc`, `sbi`, `canara`) so bank answers only use that bank's documents.
3. **Grounded Answer Synthesis**: Uses `SYSTEM_PROMPT` to answer strictly from retrieved chunks (prevents hallucination).
4. **Live Chunk Updates**: Lets you update a specific `chunk_id` in PGVector while preserving its original metadata.
5. **Document Ingestion**: Supports loading, splitting, and batch-uploading both PDF and Markdown files.

### Request Flow (`/api/v1/rag/ask`)
```text
User Question -> rag/api.py -> rag/service.py
  -> ai_router.detect_route(question)
      ├── "general_chat" -----------------> general_chat.py (Ollama LLM)
      └── "single_bank" / "multi_bank" ---> retriever.py (PGVector, k=3, score < 1.2)
                                              -> rag_chain.py (SYSTEM_PROMPT + Context + LLM)
```

### File-by-File Breakdown
- **`api.py`**: Exposes `GET /home`, `POST /ask`, and `POST /update-chunk` (maps missing chunk `ValueError` to `NotFoundError`).
- **`schemas.py`**: Defines `QueryRequest` (`question`) and `UpdateChunkRequest` (`chunk_id`, `new_text`, `metadata`).
- **`service.py`**: `ask_question()` orchestrates routing, retrieval, context joining, LLM chain invocation, and formats `retrieved_chunks` snippets.
- **`router/ai_router.py`**: Uses `get_chat_llm(temperature=0.0).with_structured_output(RouteResponse)` to return `{route, banks}`.
- **`router/router_prompt.py`**: Holds `ROUTER_SYSTEM_PROMPT` defining supported banks (`icici`, `hdfc`, `sbi`, `canara`) and JSON routing examples.
- **`chat/general_chat.py`**: Calls `get_chat_llm()` directly for non-banking questions.
- **`retrieval/retriever.py`**: `retrieve_documents()` builds PGVector metadata filters (`tenant_id`, `location`, `knowledge_base`, `company_name`, `document_type`), runs `similarity_search_with_score(k=3)`, and keeps chunks with distance `< 1.2`.
- **`generation/rag_chain.py`**: `build_rag_chain()` connects `ChatPromptTemplate` with `get_chat_llm(temperature=0.0)`.
- **`prompts/system_prompt.py`**: Active banking assistant instructions (strictly context-grounded).
- **`prompts/brand_prompt.py`**, **`prompts/compliance_prompt.py`**, **`prompts/product_prompt.py`**: Reusable specialized prompt templates prepared for future multi-prompt composition.
- **`embeddings/embeddings.py`**: Re-exports `get_embeddings()` from `app/infrastructure/llm/ollama_client.py`.
- **`ingestion/loader.py`**: `load_pdf()` validates and extracts pages from `.pdf` files via `PyPDFLoader`.
- **`ingestion/markdown_loader.py`**: `load_markdown()` reads `.md` files into LangChain `Document` objects.
- **`ingestion/splitter.py`**: `get_text_splitter()` returns `RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=150)`.
- **`ingestion/pdf_ingestion.py`**: `ingest_pdf()` splits PDFs and uploads chunks to PGVector in batches of `32` with `chunk_id` and `tenant_id` metadata.
- **`ingestion/markdown_ingestion.py`**: `ingest_markdown()` splits Markdown files and uploads chunks with full tenant/source/location metadata.

---

## 2. `app/modules/crawler/` — Automated Web & RSS Scraper

### What It Does & Main Features
1. **Bank Website Crawling**: Scans ICICI Bank and HDFC Bank homepages, picks internal links matching 21 banking keywords (`loan`, `interest-rate`, `fixed-deposit`, `credit-card`, etc.), and skips already-downloaded pages.
2. **News RSS Crawling**: Fetches latest article URLs from NDTV and IndiaToday RSS feeds using `feedparser`.
3. **Noise Removal & Cleaning**: Strips navigation menus, cookie banners, forms, images, social share buttons, ads, and footers before saving clean Markdown.
4. **Concurrent Execution**: Can crawl banks only, news only, or both at once using `asyncio.gather`.

### Flow (`/api/v1/crawler/{banks,news,all}`)
```text
POST /crawler/* -> crawler/api.py -> CrawlerService (service.py) -> pipeline.py
  ├── bank_crawler.py (Crawl4AI) -> bank_cleaner.py -> markdown_storage.py -> data/scraped/banks/
  └── news_crawler.py (feedparser + Crawl4AI) -> news_cleaner.py -> markdown_storage.py -> data/scraped/news/
```

### File-by-File Breakdown
- **`api.py`**: Exposes `POST /banks`, `POST /news`, and `POST /all`.
- **`service.py`**: `CrawlerService` wraps crawler pipeline calls with `@traceable` spans and structured logging.
- **`pipeline.py`**: Defines async `run_bank_crawler()`, `run_news_crawler()`, and `run_all_crawlers()`.
- **`configs/bank_config.py`**: Lists `BANKS_TO_CRAWL` (`ICICI Bank`, `HDFC Bank`) and `INTEREST_KEYWORDS`.
- **`configs/news_config.py`**: Lists `NEWS_SOURCES` (`NDTV`, `IndiaToday`) RSS URLs.
- **`configs/crawler_config.py`**: Builds `CrawlerRunConfig` with `PruningContentFilter(threshold=0.45)`, `DefaultMarkdownGenerator`, and CSS element exclusions.
- **`crawlers/bank_crawler.py`**: `collect_bank_data()` crawls bank pages asynchronously with `AsyncWebCrawler`.
- **`crawlers/news_crawler.py`**: `get_article_urls()` + `collect_news_data()` parses RSS feeds and crawls each article.
- **`cleaners/bank_cleaner.py`**: `clean_markdown()` removes images, forms, menu words, CTA buttons (`Apply now`, `Know more`), footers, and cookie notices.
- **`cleaners/news_cleaner.py`**: `clean_markdown()` trims content before main `#` heading, strips social/ad/sponsored blocks and junk tail sections.
- **`storage/markdown_storage.py`**: `save_markdown()` delegates to `save_text_file()` saving `URL: <url>\n\n<content>` under `settings.DATA_DIR`.
- **`utils/file_utils.py`**: `get_safe_filename(url)` turns a URL path into a safe `.md` filename.
- **`utils/text_utils.py`**: `remove_duplicate_lines(text)` removes blank and repeated lines.

---

## 3. `app/modules/image_generation/` — Multimodal Visual Search & Image Generation

### What It Does & Main Features
1. **Single Unified Assistant Endpoint**: Handles visual search, text-to-image, reference-guided image-to-image, and chat delegation from one endpoint.
2. **CLIP Visual Vector Search**: Encodes card images and text queries into L2-normalized vectors (`openai/clip-vit-base-patch32`) and finds top-k similar banking cards from `data/embeddings/icici_card.npy`.
3. **Stable Diffusion Generation (`txt2img` & `img2img`)**: Generates banking card visuals from prompts or uploaded reference images (`data/generated/`).
4. **Thread-Safe Lazy Model Loading**: Both `CLIPService` and `DiffusionService` load heavy weights only when first used (fast server startup).

### Flow (`/api/v1/image/assistant`)
```text
query + optional image_file -> image_generation/api.py -> ImageGenerationService (service.py)
  -> intent.detect_intent()
      ├── CHAT --------------> rag.service.ask_question(query)
      ├── IMAGE_SEARCH ------> retrieval.search_text() -> vector_index.search()
      └── IMAGE_GENERATION --> no file: generate_text_image() -> DiffusionService.generate_text()
                               has file: search_image(top_k=3) -> DiffusionService.generate_image()
```

### File-by-File Breakdown
- **`api.py`**: Exposes `POST /assistant` accepting `query` (`Form`) and optional `image_file` (`UploadFile`).
- **`schemas.py`**: Defines `SearchRequest` (`query`, `top_k`).
- **`service.py`**: `ImageGenerationService.process_request()` branches on `Intent` (`CHAT`, `IMAGE_SEARCH`, `IMAGE_GENERATION`), manages temp upload files, and delegates to retrieval/generation/RAG.
- **`models/clip_model.py`**: `CLIPService` lazy-loads `CLIPModel` and `CLIPProcessor` once with `threading.Lock()` and exposes `encode_image()` and `encode_text()`.
- **`models/diffusion_model.py`**: `DiffusionService` lazy-loads `StableDiffusionPipeline` and `StableDiffusionImg2ImgPipeline` from `settings.MODEL_PATH` (raising `ConfigurationError` if unset).
- **`services/intent.py`**: `detect_intent()` classifies requests into `Intent.IMAGE_GENERATION`, `Intent.IMAGE_SEARCH`, or `Intent.CHAT`.
- **`services/vector_index.py`**: `ImageVectorIndex` loads or builds `icici_card.npy` + `metadata.json` from `data/image_reference/` and resolves relative paths cleanly on `search()`.
- **`services/retrieval.py`**: `search_text()` and `search_image()` encode queries with CLIP and search `image_index`.
- **`services/image_generator.py`**: `generate_text_image()` runs `txt2img`; `generate_from_image()` retrieves top-3 similar cards, enriches the prompt with reference filenames, and runs `img2img`.
- **`utils/image_utils.py`**: `save_image()` saves output PIL images to `settings.GENERATED_DIR`.

---

## 4. `app/modules/prompt_generation/` — Brand-Guided Prompt Engine

### What It Does & Main Features
1. **Brand-Compliant Prompt Enhancement**: Takes a short user image idea and enriches it with exact colours, logo placement rules, and layout guidelines retrieved from `ICICI_Group_Brand_Guidelines_Manual.pdf`.
2. **Dedicated Vector Collection**: Stores brand manual chunks in the `prompt_engine_documents` collection on `PROMPT_DB_NAME`.
3. **Clean Modular Pipeline**: Separates PDF reading, chunking, embedding, ingestion, retrieval, context formatting, and LLM prompt writing into small single-purpose classes.

### Flow (`/api/v1/prompt`)
```text
User Prompt -> prompt_generation/api.py -> PromptGenerationService (service.py)
  -> PromptRetriever.retrieve(top_k=10)   [queries prompt_engine_documents PGVector]
  -> ContextBuilder.build(documents)      [formats [SOURCE i] blocks]
  -> PromptGenerator.generate()           [Ollama LLM writes final detailed prompt]
```

### File-by-File Breakdown
- **`api.py`**: Exposes `POST /api/v1/prompt` (`PromptRequest` -> `PromptResponse`), converting `ValueError` to `ValidationError`.
- **`schema.py`**: Defines `PromptRequest` (`prompt` with `min_length=1`) and `PromptResponse` (`user_prompt`, `retrieved_context`, `final_prompt`).
- **`service.py`**: `PromptGenerationService` (`prompt_engine_service`) orchestrates retrieval, context building, and prompt generation.
- **`services/pdf_retriever.py`**: `PDFRetriever` extracts page-numbered text (`PDFPage`) using PyMuPDF (`fitz`).
- **`services/chunker.py`**: `DocumentChunker` splits text into `DocumentChunk` objects (`chunk_size=1200`, `chunk_overlap=20`).
- **`services/embedding_service.py`**: `EmbeddingService` wraps `get_embeddings()` to embed `DocumentChunk` lists or queries.
- **`services/vector_ingestion.py`**: `VectorIngestionService.ingest_pdf()` reads a PDF, chunks it, tags metadata (`brand_guidelines`, `ICICI`), and stores it via `get_prompt_vector_store()`.
- **`services/retriever.py`**: `PromptRetriever` runs similarity search (`top_k=10`) on `prompt_engine_documents`.
- **`services/context_builder.py`**: `ContextBuilder` formats retrieved `Document` objects into readable `[SOURCE i]` sections with document name and page number.
- **`services/prompt_generator.py`**: `PromptGenerator` uses `get_chat_llm(temperature=0.2)` with strict grounding rules to output only the final image-generation prompt.

---

## 5. `app/modules/agent/` — Planned Agent Module

- Currently an **empty placeholder folder** reserved for future multi-step agentic workflows (such as tool-calling agents or the multi-channel personalized video automation workflow described in `DOCS/notebooks/vspagy_build.ipynb` and `PROJECT_SCOPE.md`).
