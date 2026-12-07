# RAG & Document Ingestion Pipeline

This document explains how documents enter the vector database and how user questions are routed, retrieved, and answered in `app/modules/rag/`.

---

## 1. Query Routing & Retrieval Flow

```mermaid
flowchart TD
    Q["POST /api/v1/rag/ask\n{question}"] --> Router["detect_route(question)\nrouter/ai_router.py"]
    Router -->|"route == 'general_chat'"| GC["general_chat(question)\nchat/general_chat.py"]
    GC --> OutGC["Return {route: 'General Chat', response}"]

    Router -->|"route in ['single_bank', 'multi_bank']\nbanks: ['icici', 'hdfc', ...]"| Ret["retrieve_documents(query, tenant_ids=route.banks)\nretrieval/retriever.py"]
    Ret --> PG[("PGVector Similarity Search\nk=3, filter={tenant_id: {$in: banks}}")]
    PG --> Score{"Filter score < 1.2"}
    Score -->|"0 docs"| Empty["Return 'No relevant documents found.'"]
    Score -->|"1..3 docs"| Ctx["Join page_content into context"]
    Ctx --> Chain["rag_chain (SYSTEM_PROMPT + context + question)\ngeneration/rag_chain.py"]
    Chain --> OutRAG["Return {tenant_ids, documents_retrieved, response, retrieved_chunks}"]
```

### Key Design Details
- **AI Router (`router/ai_router.py`, `router/router_prompt.py`)**: Uses `get_chat_llm(temperature=0.0).with_structured_output(RouteResponse)` to classify queries across supported banks (`icici`, `hdfc`, `sbi`, `canara`) or `general_chat`.
- **Distance Threshold (`retrieval/retriever.py`)**: `similarity_search_with_score(..., k=3)` returns `(Document, distance_score)`. Only chunks with `score < 1.2` are kept to avoid injecting irrelevant context.
- **Anti-Hallucination Prompt (`prompts/system_prompt.py`)**: Instructs the LLM to answer **only** from retrieved context and reply `"I couldn't find that information in the available banking documents."` when missing.
- **Specialized Prompt Templates**: `brand_prompt.py`, `compliance_prompt.py`, and `product_prompt.py` are prepared in `app/modules/rag/prompts/` for future multi-prompt composition.

---

## 2. Document Ingestion Pipeline (Markdown & PDF)

```mermaid
flowchart LR
    MD["Scraped Markdown\ndata/scraped/**/*.md"] --> MDLoad["load_markdown()\nmarkdown_loader.py"]
    PDF["PDF Documents\n*.pdf"] --> PDFLoad["load_pdf() (PyPDFLoader)\nloader.py"]

    MDLoad --> Split["RecursiveCharacterTextSplitter\nchunk_size=700, chunk_overlap=150\nsplitter.py"]
    PDFLoad --> Split

    Split --> Meta["Attach UUID chunk_id + metadata\n(tenant_id, knowledge_base, company_name,\ndocument_type, location, source, uploaded_at)"]
    Meta --> Embed["OllamaEmbeddings (EMBED_MODEL)\nollama_client.py"]
    Embed --> Store[("PGVector\nPOSTGRES_DB / VECTOR_COLLECTION")]
```

### Batch Ingestion CLI (`scripts/ingest_scraped_data.py`)
Reads `settings.DATA_DIR` (`data/scraped/`) and maps folder names via `SOURCE_MAPPING`:

| Folder | `tenant_ids` | `company_name` | `knowledge_base` | `document_type` |
| :--- | :--- | :--- | :--- | :--- |
| `ICICI_Bank` | `["icici"]` | `"icici"` | `"website"` | `"website"` |
| `HDFC_Bank` | `["hdfc"]` | `"hdfc"` | `"website"` | `"website"` |
| `SBI_BANK` | `["sbi"]` | `"sbi"` | `"website"` | `"website"` |
| `IndiaToday` | `["news"]` | `"IndiaToday"` | `"news"` | `"news_article"` |
| `NDTV` | `["news"]` | `"NDTV"` | `"news"` | `"news_article"` |

Useful CLI options:
- `python -m scripts.ingest_scraped_data --dry-run` — Preview files without writing to PostgreSQL.
- `python -m scripts.ingest_scraped_data` — Idempotent run (skips `source` files already in PGVector).
- `python -m scripts.ingest_scraped_data --force` — Re-ingests all files regardless of existing records.

---

## 3. Live Chunk Editing (`POST /api/v1/rag/update-chunk`)

Handled by `update_specific_chunk()` in `app/infrastructure/database/vector_db/vector_store.py`:
1. Verifies `chunk_id` exists in PGVector (`similarity_search(query="", k=1, filter={"chunk_id": chunk_id})`). If absent, raises `ValueError` -> HTTP `404 Not Found`.
2. Merges existing metadata with any user-supplied `metadata` overrides and adds `updated_at`.
3. Deletes the old vector record (`vs.delete(ids=[chunk_id])`) and inserts the updated text under the exact same `chunk_id` (`vs.add_documents([doc], ids=[chunk_id])`) so its embedding is recomputed cleanly.
