# Database & Vector Store Architecture

The platform uses **PostgreSQL with the `pgvector` extension** for both relational database access (SQLAlchemy) and vector similarity search (`langchain_postgres.PGVector`), plus a local **NumPy + JSON** index for CLIP image embeddings.

---

## 1. Two-Database Vector Store Design

```mermaid
flowchart LR
    Config["app/core/config.py\nSettings"] -->|"DATABASE_URL\n(POSTGRES_DB)"| RagPG[("Main RAG PostgreSQL\nCollection: VECTOR_COLLECTION")]
    Config -->|"PROMPT_DATABASE_URL\n(PROMPT_DB_NAME)"| PromptPG[("Prompt Engine PostgreSQL\nCollection: prompt_engine_documents")]

    Postgres["app/infrastructure/database/postgres.py\nengine / SessionLocal\nprompt_engine / PromptSessionLocal"] --> RagPG
    Postgres --> PromptPG

    VecStore["app/infrastructure/database/vector_db/vector_store.py\n_vector_stores[(connection, collection_name)]"] -->|"get_vector_store()"| RagPG
    VecStore -->|"get_prompt_vector_store()"| PromptPG

    Ollama["app/infrastructure/llm/ollama_client.py\nget_embeddings()"] --> VecStore
```

### Why Two Databases / Collections?
1. **Main RAG Database (`POSTGRES_DB`, collection `VECTOR_COLLECTION`)**: Stores scraped banking websites, news articles, and general knowledge PDFs indexed by `tenant_id` (`icici`, `hdfc`, `sbi`, `news`).
2. **Prompt Engine Database (`PROMPT_DB_NAME`, collection `prompt_engine_documents`)**: Isolates corporate brand guidelines (e.g. `ICICI_Group_Brand_Guidelines_Manual.pdf`) so image-prompt retrieval never mixes with customer banking rate queries.

---

## 2. SQLAlchemy Engines (`app/infrastructure/database/postgres.py`)

`postgres.py` exposes two pre-ping SQLAlchemy engines and session factories built from `settings`:
- `engine` & `SessionLocal` -> connects to `settings.DATABASE_URL`
- `prompt_engine` & `PromptSessionLocal` -> connects to `settings.PROMPT_DATABASE_URL`

Both connection strings use the `postgresql+psycopg2://` driver.

---

## 3. Cached PGVector Registry (`vector_store.py`)

`get_vector_store(collection_name=None, connection=None)` caches initialized `PGVector` objects in `_vector_stores` keyed by `(resolved_connection, resolved_collection)`:
- Calling `get_vector_store()` returns the cached RAG store (`settings.DATABASE_URL`, `settings.VECTOR_COLLECTION`).
- Calling `get_prompt_vector_store()` returns the cached Prompt Engine store (`settings.PROMPT_DATABASE_URL`, `"prompt_engine_documents"`).
- `use_jsonb=True` is enabled so metadata filters (`{"tenant_id": {"$in": [...]}}`, `{"chunk_id": "..."}`, `{"source": "..."}`) run efficiently against PostgreSQL JSONB columns.

---

## 4. Metadata Schemas Stored in PGVector

### RAG Document Chunks (`markdown_ingestion.py` & `pdf_ingestion.py`)
| Metadata Key | Example Value | Purpose |
| :--- | :--- | :--- |
| `chunk_id` | `"550e8400-e29b-..."` | Primary key UUID used for `update_specific_chunk()` |
| `tenant_id` | `"icici"`, `"hdfc"`, `"news"` | Multi-tenant isolation filter (`$in`) |
| `knowledge_base` | `"website"`, `"news"` | Logical KB grouping |
| `company_name` | `"icici"`, `"IndiaToday"` | Source organization |
| `document_type` | `"website"`, `"news_article"` | Document category |
| `location` | `"India"` | Geographic filter |
| `source` | `"E:\\...\\interest-rate.md"` | Source file path (also used for ingestion deduplication) |
| `uploaded_at` / `updated_at` | ISO timestamp | Audit tracking |

### Prompt Engine Chunks (`prompt_generation/services/vector_ingestion.py`)
| Metadata Key | Example Value | Purpose |
| :--- | :--- | :--- |
| `source` | `"ICICI_Group_Brand_Guidelines_Manual.pdf"` | Source manual filename |
| `page_number` | `16` | Exact PDF page shown in `[SOURCE i]` blocks |
| `document_type` | `"brand_guidelines"` | Identifies guideline documents |
| `company` | `"ICICI"` | Brand owner |

---

## 5. Local CLIP Visual Index (`data/embeddings/`)
Image similarity search does not use PGVector yet; it uses `data/embeddings/icici_card.npy` (38 L2-normalized float32 CLIP vectors) paired with `data/embeddings/metadata.json` (portable relative paths under `data/image_reference/`).
