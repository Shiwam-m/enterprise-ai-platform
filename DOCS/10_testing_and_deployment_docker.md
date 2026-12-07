# Testing & Deployment Guide (Automated Tests, Scripts & Docker Reference)

This document explains how automated tests work offline, how manual live scripts are organized, and how to package the application for production or Docker.

---

## 1. Automated Tests (`tests/`) vs. Manual Scripts (`scripts/`)

```mermaid
flowchart LR
    Tests["tests/ (Automated Suite)\npython -m unittest discover -s tests -v"] --> Stubs["tests/_stubs.py + unittest.mock\nNo live DB, Ollama, or GPU needed"]
    Stubs --> FastPass["Fast deterministic checks (< 1s)"]

    Scripts["scripts/ (Manual CLI Tools)"] --> Ingest["scripts/ingest_scraped_data.py\nLoads data/scraped/*.md into PGVector"]
    Scripts --> Manual["scripts/manual/*.py\nCalls live Ollama, PyMuPDF, & PGVector"]
```

### Running the Automated Suite
Run all unit & API tests offline (works with both `unittest` and `pytest`):
```bash
python -m unittest discover -s tests -v
# or (when pytest is installed from requirements.txt):
pytest -v
```

| Test File | What It Verifies |
| :--- | :--- |
| `tests/test_api_routes.py` | `/`, `/health`, `/health/ready`, `/metrics`, `/api/v1/*`, OpenAPI paths, `X-Request-ID`, global error handlers |
| `tests/test_core_config_and_logger.py` | `Settings`, `data/` paths, `.env.example` key coverage, `"app"` logger hierarchy |
| `tests/test_rag_module.py` | `ROUTER_SYSTEM_PROMPT`, `ask_question()` branches, `pdf_ingestion.ingest_pdf()` metadata |
| `tests/test_crawler_module.py` | Bank & news cleaners, safe filenames, deduplication, `save_markdown()` |
| `tests/test_image_and_prompt_modules.py` | Intent detection, `DiffusionService` lazy loading, `ImageVectorIndex` relative paths, `DocumentChunker`, `ContextBuilder`, `/api/v1/prompt`, `/api/v1/image/assistant` |

### Running Manual Scripts
- **Batch ingest scraped Markdown**:
  ```bash
  python -m scripts.ingest_scraped_data --dry-run
  python -m scripts.ingest_scraped_data
  ```
- **Ingest ICICI Brand Guidelines PDF**:
  ```bash
  python -m scripts.manual.test_prompt_ingestion
  ```
- **Interactive manual QA questions**: Follow `DOCS/MANUAL_TEST_QUESTIONS.md`.

---

## 2. Environment Setup Checklist

1. Create a virtual environment and install dependencies from `requirements.txt`:
   ```bash
   python -m venv .venv
   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `.env` and fill in your PostgreSQL password, `MODEL_PATH`, `DATA_DIR`, and optional `LANGCHAIN_API_KEY`.
3. Install Playwright browsers if you run the Crawl4AI web scraper:
   ```bash
   crawl4ai-setup
   ```

---

## 3. Reference Docker & Docker Compose Setup (Future Roadmap)

> Note: No `Dockerfile` exists at the repository root yet. Use the reference templates below when containerizing per `PROJECT_SCOPE.md`.

### Reference `Dockerfile`
```dockerfile
FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY scripts/ ./scripts/

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Reference `docker-compose.yml`
```yaml
services:
  db:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  api:
    build: .
    env_file:
      - .env
    environment:
      POSTGRES_HOST: db
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    depends_on:
      - db

volumes:
  pgdata:
```
*(Remember to also create the `PROMPT_DB_NAME` database with `CREATE EXTENSION IF NOT EXISTS vector;` and point `OLLAMA` host or run an `ollama` service container.)*
