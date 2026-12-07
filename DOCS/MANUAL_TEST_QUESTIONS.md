# Manual QA & Verification Questions (`Enterprise AI Platform`)

Use this playbook to manually test every endpoint, router branch, edge case, and AI pipeline after starting the application.

---

## Pre-Flight Checklist (Before Running Questions)

1. **PostgreSQL + `pgvector`**: Ensure PostgreSQL is running with both `POSTGRES_DB` and `PROMPT_DB_NAME` databases created and `vector` extension enabled.
2. **Ollama**: Ensure Ollama is running locally with `OLLAMA_MODEL` and `EMBED_MODEL` pulled (`ollama list`).
3. **Ingest Knowledge Bases** (if not already populated):
   ```bash
   python -m scripts.ingest_scraped_data --dry-run
   python -m scripts.ingest_scraped_data
   python -m scripts.manual.test_prompt_ingestion
   ```
4. **Start the API Server**:
   ```bash
   uvicorn app.main:app --reload
   ```
5. **Open Swagger UI**: Visit `http://127.0.0.1:8000/docs` (or use the `curl` commands below).

---

## 1. System, Readiness & Observability Checks

| # | Check | Command / Action | Expected Result |
| :- | :--- | :--- | :--- |
| **1.1** | Root info | `curl "http://127.0.0.1:8000/"` | `200 OK` with `service: "Enterprise AI Platform"`, `version: "1.0.0"`, `docs_url: "/docs"` |
| **1.2** | Liveness | `curl -i "http://127.0.0.1:8000/health"` | `200 OK`, `status: "healthy"`, headers include `X-Request-ID` & `X-Process-Time-Ms` |
| **1.3** | Request ID echo | `curl -i -H "X-Request-ID: qa-test-01" "http://127.0.0.1:8000/api/v1/rag/home"` | `200 OK`, response header echoes `X-Request-ID: qa-test-01`, and `app.log` logs `[req=qa-test-01]` |
| **1.4** | Readiness | `curl "http://127.0.0.1:8000/health/ready"` | `200 OK` (`status: "ready"`) when both PostgreSQL DBs are up; `503` (`degraded`) if DB is stopped |
| **1.5** | Metrics | `curl "http://127.0.0.1:8000/metrics"` | `200 OK` JSON showing incremented `total_requests` and per-route `avg_latency_ms` |

---

## 2. Multi-Tenant RAG (`POST /api/v1/rag/ask`)

> Tip: Paste the JSON body directly into `POST /api/v1/rag/ask` in Swagger (`/docs`), or use the `curl` snippet pattern:
> ```bash
> curl -X POST "http://127.0.0.1:8000/api/v1/rag/ask" -H "Content-Type: application/json" -d '{"question": "<QUESTION_HERE>"}'
> ```

### A. General Chat Route (`general_chat`) — No Bank Mentioned
| # | Question JSON | Expected Behavior |
| :- | :--- | :--- |
| **2.1** | `{"question": "Who is the Prime Minister of India?"}` | Routes to `general_chat` (no vector DB lookup); returns `"route": "General Chat"` with LLM answer. |
| **2.2** | `{"question": "Explain the difference between a fixed deposit and a recurring deposit in simple terms."}` | Routes to `general_chat`; answers conceptually without requiring retrieved bank docs. |
| **2.3** | `{"question": "What does compound interest mean?"}` | Routes to `general_chat`; concise general financial explanation. |

### B. Single-Bank RAG — ICICI Bank (`single_bank`, `banks: ["icici"]`)
| # | Question JSON | Grounded Source in `data/scraped/banks/ICICI_Bank/` | Expected Behavior |
| :- | :--- | :--- | :--- |
| **2.4** | `{"question": "What are ICICI Bank's latest fixed deposit, iWish, and recurring deposit interest rates?"}` | `interest-rate.md` | Mentions FD up to `6.50%`, iWish up to `7.10%`, RD up to `7.10%`, with `documents_retrieved > 0` and ICICI `retrieved_chunks`. |
| **2.5** | `{"question": "What types of business current accounts does ICICI Bank offer, such as Escrow, RERA, or GeM accounts?"}` | `business-banking_accounts_current-account*.md` | Summarizes ICICI business current account offerings from retrieved ICICI chunks only. |
| **2.6** | `{"question": "Does ICICI Bank offer an overdraft facility against a fixed deposit for businesses?"}` | `business-banking_fixed-deposit_overdraft-against-fd.md` | Answers using retrieved ICICI business FD overdraft document. |
| **2.7** | `{"question": "What business credit and debit cards are available from ICICI Bank?"}` | `business-banking_cards_business-credit-card.md`, `business-banking_cards_business-debit-card.md` | Lists ICICI business card details from retrieved context without inventing external offers. |

### C. Single-Bank RAG — HDFC Bank (`single_bank`, `banks: ["hdfc"]`)
| # | Question JSON | Grounded Source in `data/scraped/banks/HDFC_Bank/` | Expected Behavior |
| :- | :--- | :--- | :--- |
| **2.8** | `{"question": "What are HDFC Bank's interest rates for Home Loan, Personal Loan, Car Loan, and Fixed Deposits?"}` | `interest-rates.md` | Cites Home Loan `7.90% Onwards`, Personal Loan `9.99% Onwards`, Car Loan `9.32% Onwards`, Fixed Deposits `6.45%` (`+0.50%` Senior Citizen). |
| **2.9** | `{"question": "What is the FCNR-USD Fixed Deposit interest rate offered by HDFC Bank?"}` | `interest-rates.md`, `fixed-deposit_foreign-currency-non-resident-fixed-deposit-fcnr-fd.html.md` | Mentions FCNR-USD FD `6.00% p.a.` for `3 to 5 years`. |
| **2.10** | `{"question": "Tell me about HDFC Bank's EasyShop Woman's Advantage Debit Card."}` | `debit-cards_easyshop-womans-advantage-debit-card.md` | Summarizes features/benefits strictly from the HDFC debit card document. |
| **2.11** | `{"question": "What is HDFC Bank's Kisan Club Savings Account?"}` | `agri-banking_rural-account_kisan-club-savings-account.md` | Answers from retrieved HDFC agri/rural account context. |

### D. Multi-Bank Comparison (`multi_bank`, `banks: ["icici", "hdfc"]`)
| # | Question JSON | Expected Behavior |
| :- | :--- | :--- |
| **2.12** | `{"question": "Compare ICICI Bank and HDFC Bank fixed deposit interest rates."}` | Router returns `multi_bank` with `["icici", "hdfc"]`; response compares ICICI (`6.50%`) and HDFC (`6.45% + 0.50% senior citizen`) from retrieved chunks. |
| **2.13** | `{"question": "Compare commercial and business credit card options from ICICI Bank and HDFC Bank."}` | Retrieves from both `icici` and `hdfc` tenants and gives one deduplicated comparison. |
| **2.14** | `{"question": "Compare ICICI Bank and HDFC Bank savings account or NRI banking options."}` | Retrieves across `icici` and `hdfc` and summarizes clearly. |

### E. Negative, Missing-Tenant & Anti-Hallucination Checks
> Note: `data/scraped/banks/SBI_BANK/sbi_bank.md` is currently `0` bytes (empty), and Canara Bank has no scraped files.

| # | Question JSON | Expected Behavior |
| :- | :--- | :--- |
| **2.15** | `{"question": "What are SBI Bank's home loan interest rates?"}` | Router selects `sbi`, retrieval returns `0` docs (or no SBI rate context) -> returns `"No relevant documents found."` or `"I couldn't find that information in the available banking documents."` (must **not** fabricate SBI rates). |
| **2.16** | `{"question": "Compare ICICI Bank and SBI fixed deposit interest rates."}` | Retrieves ICICI docs only; should state ICICI info and clearly note SBI data is unavailable rather than inventing SBI numbers. |
| **2.17** | `{"question": "What are Canara Bank's current gold loan rates?"}` | No Canara docs exist -> must return fallback message, never hallucinated numbers. |
| **2.18** | `{"question": "What is ICICI Bank's Mars colonization loan policy?"}` | Out-of-scope topic -> fallback message (`"I couldn't find that information in the available banking documents."` or `"No relevant documents found."`). |

### F. Chunk Update Endpoint (`POST /api/v1/rag/update-chunk`)
| # | Request | Expected Behavior |
| :- | :--- | :--- |
| **2.19** | Copy a real `chunk_id` returned in `retrieved_chunks` from test **2.4**, and call `POST /api/v1/rag/update-chunk` with `{"chunk_id": "<real_id>", "new_text": "<updated_text>", "metadata": {"verified": true}}` | `200 OK` (`Chunk <id> updated successfully`). Re-asking **2.4** reflects updated chunk text. |
| **2.20** | `POST /api/v1/rag/update-chunk` with `{"chunk_id": "nonexistent-id-999", "new_text": "test"}` | `404 Not Found` (`{"error": "not_found", ...}`), no traceback leaked. |

---

## 3. Brand-Guided Prompt Generation (`POST /api/v1/prompt`)

> Grounded in `data/knowledge_base/icici/ICICI_Group_Brand_Guidelines_Manual.pdf` (18 pages).
> ```bash
> curl -X POST "http://127.0.0.1:8000/api/v1/prompt" -H "Content-Type: application/json" -d '{"prompt": "<PROMPT_HERE>"}'
> ```

| # | Request JSON | Expected Verification |
| :- | :--- | :--- |
| **3.1** | `{"prompt": "Design an ICICI Bank debit card web banner following brand guidelines"}` | `retrieved_context` cites `ICICI_Group_Brand_Guidelines_Manual.pdf`; `final_prompt` reflects ICICI corporate colours (Blue/Maroon/Orange/Grey), `I-man + ICICI` logo rules, and concise web banner copy. |
| **3.2** | `{"prompt": "Create an in-branch poster for ICICI Bank home loans"}` | Retrieves BTL poster rules (headline max 8–10 words, 20% bottom vignette, CTA `"…contact our branch executive"`). |
| **3.3** | `{"prompt": "Design an ICICI Bank promotional emailer header"}` | Retrieves Online Media E-mailer rules (top logo band, clean clutter-free layout, non-colloquial tone). |
| **3.4** | `{"prompt": "Create a minimalist sunset mountain landscape wallpaper"}` | Preserves the user's subject cleanly without forcing unrelated ICICI branding into the scene. |
| **3.5** | `{"prompt": ""}` | `422 Unprocessable Entity` (Pydantic `min_length=1` validation). |

---

## 4. Image Assistant (`POST /api/v1/image/assistant`)

Uses `multipart/form-data` (`query` form field + optional `image_file` upload).

| # | Intent | `curl` / Swagger Input | Expected Verification |
| :- | :--- | :--- | :--- |
| **4.1** | `IMAGE_SEARCH` (ICICI) | `curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" -F "query=show similar ICICI coral credit card"` | `intent: "image_search"`, returns top 5 results from `data/image_reference/` with `card_coral.jpg` / `Rupay_coral_Cardshot.jpg` near the top. |
| **4.2** | `IMAGE_SEARCH` (HDFC) | `curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" -F "query=find HDFC millennia credit card"` | `intent: "image_search"`, returns matching HDFC card paths under `data/image_reference/Hdfc_card/`. |
| **4.3** | `IMAGE_GENERATION` (txt2img) | `curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" -F "query=design a modern dark blue and orange corporate banking debit card"` | `intent: "image_generation"`, creates a `.png` file inside `data/generated/` (requires valid `MODEL_PATH`). |
| **4.4** | `IMAGE_GENERATION` (img2img) | `curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" -F "query=create a metallic luxury version of this card" -F "image_file=@data/image_reference/icici_images/card_coral.jpg"` | `intent: "image_generation"`, logs top-3 CLIP matches, saves generated PNG to `data/generated/`, and removes temp file from `data/temp/`. |
| **4.5** | `CHAT` delegation | `curl -X POST "http://127.0.0.1:8000/api/v1/image/assistant" -F "query=What is HDFC Bank's home loan interest rate?"` | `intent: "chat"`, delegates to `ask_question()` and returns HDFC home loan rate (`7.90% Onwards`). |

---

## 5. Web & RSS Crawler (`POST /api/v1/crawler/*`) — Optional Live Network Checks

| # | Check | Command | Expected Verification |
| :- | :--- | :--- | :--- |
| **5.1** | Crawl news RSS | `curl -X POST "http://127.0.0.1:8000/api/v1/crawler/news"` | `200 OK` (`{"status": "success", "message": "News crawler completed."}`), new `.md` articles saved in `data/scraped/news/{NDTV,IndiaToday}/`. |
| **5.2** | Crawl bank sites | `curl -X POST "http://127.0.0.1:8000/api/v1/crawler/banks"` | `200 OK` (`{"status": "success", "message": "Bank crawler completed."}`), cleaned `.md` files saved in `data/scraped/banks/{ICICI_Bank,HDFC_Bank}/`. |
