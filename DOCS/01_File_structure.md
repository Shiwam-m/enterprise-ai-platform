# Enterprise AI Platform — Complete File & Folder Structure

This file explains what every folder contains and what every file does in simple `# comment` form so you can quickly understand the whole project.

---

## Quick Overview of Top-Level Folders

| Folder | Simple Purpose |
| :--- | :--- |
| `app/` | Main Python application source code (API, core settings, DB/LLM infrastructure, AI modules, observability) |
| `data/` | Datasets, scraped Markdown files, brand PDFs, card reference images, CLIP embeddings, and generated images |
| `DOCS/` | Project documentation, architecture notes, manual QA questions, and Jupyter notebooks |
| `scripts/` | Command-line helper scripts you run manually (batch DB ingestion, live test scripts) |
| `tests/` | Automated unit & API tests (`unittest` / `pytest`) using mocks so no live DB or GPU is needed |

---

## Complete Project Tree (`#` Explained)

```text
enterprise-ai-platform/                      # Project root folder
│
├── app/                                     # Main backend application source code
│   ├── main.py                              # FastAPI startup entry point (sets up logging, tracing, middleware, error handlers, routes)
│   ├── rag_all_code.txt                     # Old combined text snapshot of RAG code kept for quick reference
│   │
│   ├── api/                                 # API gateway layer (exposes HTTP URLs)
│   │   ├── health.py                        # System routes: "/" (app info), "/health" (liveness), "/health/ready" (DB readiness), "/metrics"
│   │   └── routes.py                        # Combines system routes + "/api/v1" routes for rag, crawler, image, and prompt modules
│   │
│   ├── core/                                # App-wide settings, logging, and error handling
│   │   ├── config.py                        # Loads .env into Pydantic Settings (DB URLs, Ollama models, folder paths, log config)
│   │   ├── exceptions.py                    # Custom error classes (ValidationError, NotFoundError, etc.) + safe global JSON error handlers
│   │   └── logger.py                        # Configures console + rotating "app.log" file logging with request_id support
│   │
│   ├── infrastructure/                      # Connections to external tools (Databases, LLMs, File Storage)
│   │   ├── database/                        # Database & vector store connections
│   │   │   ├── postgres.py                  # SQLAlchemy engines & sessions for main RAG DB and Prompt Engine DB
│   │   │   └── vector_db/
│   │   │       └── vector_store.py          # Shared PGVector manager (get_vector_store, get_prompt_vector_store, update_specific_chunk)
│   │   ├── llm/                             # Language model & embedding factories
│   │   │   └── ollama_client.py             # Creates ChatOllama and OllamaEmbeddings instances from settings
│   │   └── storage/                         # File-saving utilities
│   │       └── file_storage.py              # Reusable helpers to save UTF-8 text files and UUID PNG images
│   │
│   ├── modules/                             # Feature modules (each business feature has its own folder)
│   │   ├── agent/                           # Planned future AI agent module (currently empty placeholder)
│   │   │
│   │   ├── crawler/                         # Web & RSS scraper for bank pages and news articles
│   │   │   ├── api.py                       # Endpoints: POST /api/v1/crawler/{banks, news, all}
│   │   │   ├── pipeline.py                  # Async functions that trigger bank, news, or both crawlers together
│   │   │   ├── service.py                   # Service wrapper with LangSmith tracing and logging for crawler actions
│   │   │   ├── configs/                     # Crawler settings and target URLs
│   │   │   │   ├── bank_config.py           # Target bank URLs (ICICI, HDFC) and banking filter keywords
│   │   │   │   ├── crawler_config.py        # Crawl4AI settings (content pruning filter, CSS exclusions, cache bypass)
│   │   │   │   └── news_config.py           # News RSS feed URLs (NDTV, IndiaToday)
│   │   │   ├── crawlers/                    # Actual crawling logic
│   │   │   │   ├── bank_crawler.py          # Crawls bank homepages, finds keyword-matching links, cleans & saves Markdown
│   │   │   │   └── news_crawler.py          # Reads news RSS feeds with feedparser, crawls articles, cleans & saves Markdown
│   │   │   ├── cleaners/                    # Cleans messy scraped HTML/Markdown before saving
│   │   │   │   ├── bank_cleaner.py          # Removes nav menus, images, forms, cookie banners, footers, and duplicate lines
│   │   │   │   └── news_cleaner.py          # Keeps article body from title, removes social share links, ads, and footers
│   │   │   ├── storage/                     # Crawler output writer
│   │   │   │   └── markdown_storage.py      # Saves cleaned Markdown with "URL: ..." header into DATA_DIR
│   │   │   └── utils/                       # Small helper functions for crawler
│   │   │       ├── file_utils.py            # Converts web URLs into safe Windows/Linux .md filenames
│   │   │       └── text_utils.py            # Removes duplicate lines from scraped text
│   │   │
│   │   ├── image_generation/                # Multimodal card search (CLIP) + image creation (Stable Diffusion)
│   │   │   ├── api.py                       # Endpoint: POST /api/v1/image/assistant (takes query text + optional image upload)
│   │   │   ├── schemas.py                   # SearchRequest Pydantic schema (legacy/optional search model)
│   │   │   ├── service.py                   # Routes request by intent: CHAT -> RAG, IMAGE_SEARCH -> CLIP, IMAGE_GENERATION -> SD
│   │   │   ├── models/                      # Deep learning model wrappers
│   │   │   │   ├── __init__.py              # Package marker
│   │   │   │   ├── clip_model.py            # Lazy-loaded thread-safe CLIP model for text and image embeddings
│   │   │   │   └── diffusion_model.py       # Lazy-loaded thread-safe Stable Diffusion txt2img and img2img pipelines
│   │   │   ├── services/                    # Core image assistant business logic
│   │   │   │   ├── __init__.py              # Package marker
│   │   │   │   ├── intent.py                # Keyword + upload-based intent classifier (CHAT, IMAGE_SEARCH, IMAGE_GENERATION)
│   │   │   │   ├── retrieval.py             # Searches CLIP vector index by text query or input image
│   │   │   │   ├── vector_index.py          # Loads/builds icici_card.npy + metadata.json and runs cosine/dot similarity search
│   │   │   │   └── image_generator.py       # Runs txt2img, or img2img enriched with top-3 similar reference card styles
│   │   │   └── utils/                       # Image helper utilities
│   │   │       ├── __init__.py              # Package marker
│   │   │       └── image_utils.py           # Saves generated images to data/generated/ as UUID PNGs
│   │   │
│   │   ├── prompt_generation/               # Brand-guidelines-aware prompt writer for image generation
│   │   │   ├── api.py                       # Endpoint: POST /api/v1/prompt (returns user prompt, retrieved rules, final prompt)
│   │   │   ├── schema.py                    # PromptRequest and PromptResponse Pydantic schemas
│   │   │   ├── service.py                   # PromptGenerationService connecting retriever, context builder, and LLM generator
│   │   │   └── services/                    # Modular single-responsibility pipeline steps
│   │   │       ├── pdf_retriever.py         # Extracts page-by-page text from PDFs using PyMuPDF (fitz)
│   │   │       ├── chunker.py               # Splits PDF page text into overlapping DocumentChunk pieces
│   │   │       ├── embedding_service.py     # Generates embeddings for chunks and queries (for standalone scripts/tests)
│   │   │       ├── vector_ingestion.py      # Loads brand manual PDF, chunks it, and stores it in prompt_engine PGVector DB
│   │   │       ├── retriever.py             # Searches prompt_engine PGVector DB for top-k brand guideline chunks
│   │   │       ├── context_builder.py       # Formats retrieved chunks into [SOURCE i] text blocks for the LLM
│   │   │       └── prompt_generator.py      # Uses ChatOllama to turn user request + brand context into a detailed image prompt
│   │   │
│   │   └── rag/                             # Multi-tenant Banking & News Q&A engine
│   │       ├── api.py                       # Endpoints: GET /api/v1/rag/home, POST /ask, POST /update-chunk
│   │       ├── schemas.py                   # QueryRequest and UpdateChunkRequest Pydantic models
│   │       ├── service.py                   # Orchestrates AI routing -> general chat OR tenant-filtered PGVector RAG answer
│   │       ├── chat/                        # Non-RAG direct LLM conversation
│   │       │   └── general_chat.py          # Answers general non-bank questions directly using Ollama LLM
│   │       ├── router/                      # Decides which bank(s) or general chat a question belongs to
│   │       │   ├── ai_router.py             # Uses structured LLM output (RouteResponse) to pick route + bank tenant list
│   │       │   └── router_prompt.py         # System prompt rules & examples for general_chat / single_bank / multi_bank
│   │       ├── retrieval/                   # Vector database search
│   │       │   └── retriever.py             # Searches PGVector filtered by tenant_id, location, knowledge_base & score < 1.2
│   │       ├── generation/                  # Answer synthesis
│   │       │   └── rag_chain.py             # Builds LangChain prompt | llm chain for grounded RAG responses
│   │       ├── prompts/                     # System & domain instruction templates
│   │       │   ├── system_prompt.py         # Active banking assistant prompt (answer only from retrieved context)
│   │       │   ├── brand_prompt.py          # Executive brand-voice guidelines (available for future prompt composition)
│   │       │   ├── compliance_prompt.py     # Financial/legal caution rules (available for future prompt composition)
│   │       │   └── product_prompt.py        # Verified product-detail rules (available for future prompt composition)
│   │       ├── embeddings/                  # RAG embedding wrapper
│   │       │   └── embeddings.py            # Re-exports shared get_embeddings() from infrastructure/llm
│   │       └── ingestion/                   # Document loaders, splitters, and DB ingestion pipelines
│   │           ├── loader.py                # Loads & validates PDF files using PyPDFLoader
│   │           ├── markdown_loader.py       # Reads UTF-8 Markdown files into LangChain Document objects
│   │           ├── splitter.py              # Splits text using RecursiveCharacterTextSplitter (chunk_size=700, overlap=150)
│   │           ├── pdf_ingestion.py         # Splits & uploads PDF chunks to PGVector in batches of 32
│   │           └── markdown_ingestion.py    # Splits & uploads Markdown chunks to PGVector with tenant/source metadata
│   │
│   └── observability/                       # Cross-cutting monitoring, tracing, and HTTP metrics
│       ├── context.py                       # ContextVar holding request_id + RequestIdFilter for log formatting
│       ├── tracing.py                       # Configures LangSmith tracing from Settings and exports @traceable
│       ├── metrics.py                       # In-memory request/latency counter + PostgreSQL/MODEL_PATH readiness checks
│       └── middleware.py                    # FastAPI middleware adding X-Request-ID, X-Process-Time-Ms, and request logs
│
├── data/                                    # Runtime storage & datasets (outside app/ source code)
│   ├── embeddings/                          # Precomputed CLIP visual search index
│   │   ├── icici_card.npy                   # NumPy array of 38 normalized CLIP reference card embeddings
│   │   └── metadata.json                    # Maps each embedding index to relative path under data/image_reference/
│   ├── generated/                           # Output folder where Stable Diffusion saves generated .png images
│   ├── image_reference/                     # Reference banking card images indexed by CLIP
│   │   ├── Hdfc_card/                       # 9 HDFC debit/credit card images
│   │   └── icici_images/                    # 29 ICICI debit/credit card images
│   ├── knowledge_base/                      # Brand guideline PDFs organized by bank
│   │   ├── hdfc/                            # Placeholder folder for future HDFC brand manuals (empty)
│   │   ├── icici/                           # Contains ICICI_Group_Brand_Guidelines_Manual.pdf (18 pages)
│   │   └── sbi/                             # Placeholder folder for future SBI brand manuals (empty)
│   ├── scraped/                             # Cleaned Markdown pages collected by crawler (323 files total)
│   │   ├── banks/                           # Bank websites: HDFC_Bank (29), ICICI_Bank (141), SBI_BANK (1 empty file)
│   │   └── news/                            # News RSS articles: IndiaToday (116), NDTV (36)
│   └── temp/                                # Temporary folder holding uploaded images during img2img requests
│
├── DOCS/                                    # Project documentation, QA playbooks & research notebooks
│   ├── 01_File_structure.md                 # This file: complete annotated file & folder guide
│   ├── 02_question_testing_file.md          # Personal notes on running backend/UI testing
│   ├── 04_modules.md                        # Detailed guide to every module under app/modules/
│   ├── 05_Image_model_implementation.md     # Planned doc for CLIP + Stable Diffusion image pipeline (currently empty)
│   ├── MANUAL_TEST_QUESTIONS.md             # Complete manual QA test questions, curl commands & expected outputs
│   ├── Prompt_generation.txt                # Early development notes & ideas for Prompt Engine
│   └── notebooks/                           # Experimental Jupyter notebooks & study notes
│       ├── 01_crawler.ipynb                 # Crawler experiments
│       ├── 02_image_generation.ipynb        # Placeholder notebook (empty)
│       ├── 03_scraped_data_&_ingestion&comond.md # Placeholder note (empty)
│       ├── prompt_generation.ipynb          # Placeholder notebook (empty)
│       ├── rag.ipynb                        # RAG pipeline & routing experiments
│       ├── some_topics.ipynb                # Notes on scripts/ vs tests/ vs notebooks/ & PowerShell tips
│       ├── vspagy_build.ipynb               # Business automation idea notes for VSPage personalized videos
│       └── zz_questions.ipynb               # Python/FastAPI architecture learning Q&A notes
│
├── scripts/                                 # Operational CLI scripts (run manually by developer/operator)
│   ├── ingest_scraped_data.py               # Batch-ingests data/scraped/*.md into PGVector (--dry-run / --force, skips duplicates)
│   └── manual/                              # Live-DB / live-LLM manual verification scripts (moved out of tests/)
│       ├── test_chunker.py                  # Manually prints sample DocumentChunker output
│       ├── test_context_builder.py          # Manually tests PromptRetriever + ContextBuilder against live DB
│       ├── test_pdf_loader.py               # Manually tests PyMuPDF PDF extraction on ICICI Brand Guidelines PDF
│       ├── test_prompt_generator.py         # End-to-end live test generating an image prompt via Ollama
│       ├── test_prompt_ingestion.py         # Seeds ICICI_Group_Brand_Guidelines_Manual.pdf into prompt_engine DB
│       ├── test_prompt_retriever.py         # Queries prompt_engine PGVector DB and prints matching chunks
│       ├── test_prompt_vector_store.py      # Checks prompt_engine PGVector connection
│       └── text_embeddings.py               # Tests embedding ICICI PDF chunks via OllamaEmbeddings
│
├── tests/                                   # Fast offline automated unit & API test suite (unittest / pytest)
│   ├── _stubs.py                            # In-memory fake stubs for heavy external libs (Torch, Diffusers, PGVector, Ollama)
│   ├── test_api_routes.py                   # Tests /, /health, /health/ready, /metrics, /api/v1/*, headers & error handlers
│   ├── test_core_config_and_logger.py       # Tests Settings, data/ paths, .env.example completeness & logger hierarchy
│   ├── test_crawler_module.py               # Tests bank/news cleaners, safe filenames, dedup & save_markdown()
│   ├── test_image_and_prompt_modules.py     # Tests intent, Diffusion lazy loading, CLIP index, chunker, context & endpoints
│   └── test_rag_module.py                   # Tests router prompt consistency, ask_question() branches & PDF ingestion metadata
│
├── .env                                     # Your local private environment secrets & paths (gitignored, never commit)
├── .env.example                             # Safe template showing all required .env variable names
├── .gitignore                               # Tells Git to ignore .venv, __pycache__, .env, app.log*, data/temp/, data/generated/
├── app.log                                  # Runtime log file written automatically by RotatingFileHandler
├── PROJECT_SCOPE.md                         # High-level project vision, goals & roadmap notes
├── README.md                                # Main project documentation, architecture diagram & quickstart guide
├── requirements.txt                         # Python package dependencies needed to run & test the project
└── test.ipynb                               # Root scratchpad notebook for RAG pipeline testing
```
