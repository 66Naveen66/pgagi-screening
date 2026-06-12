<div align="center">

# 🧠 RAG Interview Platform — AI-Powered Candidate Screening

**A RAG-grounded, role-based technical interviewer.** Upload a résumé, pick a role, and an AI conducts an adaptive interview where every question is grounded in a curated knowledge base (an ML textbook) via real vector retrieval — then produces a structured evaluation report.

[Architecture](#-architecture) · [RAG Pipeline](#-the-rag-pipeline-the-core) · [Quick Start](#-quick-start) · [API](#-api-reference) · [Design Decisions](#-key-design-decisions)

</div>

---

## 📹 Demo

> **Demo video:** _add link here_ · **Screenshots:** `docs/screenshots/`

| Upload + parsing | Interview room | Report |
|---|---|---|
| ![upload](docs/screenshots/upload.png) | ![interview](docs/screenshots/interview.png) | ![report](docs/screenshots/report.png) |

*Résumé parsing extracts a real skills/tech/domains profile; questions cite the source textbook; the report grades answers against the retrieved material.*

---

## ✨ What it does

1. **Candidate entry** — upload a résumé (PDF or text) and select a target role.
2. **Résumé processing** — parse the document and extract technologies, skills, and domains.
3. **Context construction** — turn *(résumé ⊕ role)* into retrieval queries and interview topics.
4. **RAG retrieval** — vector-search a **role-specific** corpus for the most relevant, grounded passages.
5. **Question generation** — the LLM writes questions **grounded strictly in the retrieved text**, resume-aware, with **adaptive difficulty** (beginner → expert).
6. **Interactive interview** — answer in a streaming-feel UI; session state is persisted.
7. **Evaluation** — answers are graded **against the source material** (anti-hallucination), producing strengths, weaknesses, skill assessment, an overall score, and a hiring recommendation.
8. **Full traceability** — every question records the exact chunks + similarity scores that grounded it.

---

## 🏗 Architecture

Clean / hexagonal layering: transport (routers) → application (services) → persistence (repositories) → infrastructure (DB, vector store, LLM) behind interfaces.

```mermaid
flowchart TB
    subgraph CLIENT["🖥️ Next.js 15 (TS · Tailwind · shadcn · Framer Motion)"]
        P["Landing · Upload · Interview Room · Report"]
    end
    subgraph API["⚙️ FastAPI"]
        MW["Middleware: CORS · Error handler · Request logging"]
        R["Routers: /resumes /roles /interviews /questions /answers /reports"]
    end
    subgraph APP["🧠 Service layer"]
        S["ResumeService · RoleService · RAGService · QuestionService · InterviewService · EvaluationService"]
    end
    subgraph RAG["🔎 RAG"]
        L["PDF Loader (PyMuPDF)"] --> CH["Chunker (Recursive splitter)"] --> EM["MiniLM embeddings"] --> VDB[("ChromaDB")]
        RET["Retriever (top-k cosine)"] --> VDB
    end
    subgraph INFRA["🗄️ Infrastructure"]
        PG[("PostgreSQL")]
        LLM["Gemini / Ollama / Fake - LLMProvider interface"]
    end
    CLIENT -->|REST| MW --> R --> S
    S --> RET
    S --> LLM
    S --> PG
```

**End-to-end data flow (one question):**

```mermaid
sequenceDiagram
    autonumber
    actor U as Candidate
    participant FE as Next.js
    participant API as FastAPI
    participant QS as QuestionService
    participant RAG as RAGService
    participant VDB as ChromaDB
    participant LLM as Gemini
    participant DB as PostgreSQL
    U->>FE: upload résumé + pick role
    FE->>API: POST /interviews (résumé, role)
    API->>DB: parse → store profile + interview
    FE->>API: POST /interviews/{id}/questions/next
    API->>QS: next_question(profile, role, history)
    QS->>RAG: retrieve(query ← résumé ⊕ role ⊕ topic)
    RAG->>VDB: top-k similarity search
    VDB-->>RAG: chunks + scores
    RAG->>DB: log RetrievalLogs (chunk, score, page)
    QS->>LLM: prompt(résumé ⊕ role ⊕ context ⊕ difficulty)
    LLM-->>QS: grounded question
    QS->>DB: store Question (+ provenance)
    QS-->>FE: stream question
    U->>FE: answer → POST /answers
    Note over API,DB: …repeat, then POST /report → single-call evaluation
```

---

## 🔬 The RAG pipeline (the core)

**Ingestion (offline, `scripts/ingest_corpus.py`)**
- **Load** the role's textbook with **PyMuPDF**, page by page, stripping boilerplate/footers (page-level provenance preserved).
- **Chunk** with `RecursiveCharacterTextSplitter` — **800 chars / 120 overlap**. The 800 is deliberate: ~200 tokens, safely under MiniLM's **256-token** cap so no chunk is silently truncated; overlap keeps cross-boundary concepts retrievable.
- **Embed** with **`sentence-transformers/all-MiniLM-L6-v2`** (local, free, 384-dim, normalized → cosine = dot product).
- **Store** in **ChromaDB** (`hnsw:space=cosine`), one collection per role. Ingestion is **idempotent** (file checksum) and records provenance (chunk size, model, counts) in `knowledge_base_documents`.

> **3 role tracks, all 7 provided textbooks → 7,637 vectors:**
> **AI/ML Engineer** (Mitchell · Burkov · ML for Beginners) · **Data Scientist** (Intro to ML with Python · Brownlee) · **ML Research** (Bishop PRML · AI/ML/DL). Each role retrieves only from its own collection.

**Retrieval (online)**
- A query is built from the résumé's skills/domains + the role's emphasis (so the **résumé drives topic selection** — FR9).
- Top-k cosine search returns ranked chunks with **similarity scores + source pages**, all logged to `retrieval_logs` — giving end-to-end **traceability** (`query → chunks → question → answer → score`).

**Generation & grounding**
- The prompt fuses **résumé ⊕ role ⊕ retrieved context ⊕ difficulty ⊕ "don't repeat / stay grounded"** rules and requests JSON.
- Anti-hallucination: questions and answer-grading are both constrained to the retrieved material.

---

## 🧰 Tech stack

| Layer | Choice |
|---|---|
| Frontend | **Next.js 15** (App Router), TypeScript, TailwindCSS v4, shadcn-style UI, Framer Motion |
| Backend | **FastAPI**, SQLAlchemy 2.0 (async), Pydantic v2, Alembic, Uvicorn |
| Database | **PostgreSQL** (SQLite for local dev/tests) |
| RAG | **ChromaDB**, sentence-transformers (**all-MiniLM-L6-v2**), LangChain text-splitter, PyMuPDF/pdfplumber |
| LLM | **Google Gemini 2.5 Flash** via `google-genai` (behind a swappable `LLMProvider` interface; `fake` provider for offline/CI) |
| Infra | Docker + docker-compose; deployable to Render (backend) + Vercel (frontend) |

---

## 📂 Project structure

```
rag-interview-platform/
├── backend/
│   ├── app/
│   │   ├── api/            # routers + dependency injection
│   │   ├── core/           # config, logging, exceptions
│   │   ├── db/             # Base, async session, 8 ORM models
│   │   ├── schemas/        # Pydantic DTOs (wire contract)
│   │   ├── repositories/   # persistence (one per aggregate)
│   │   ├── services/       # business logic
│   │   ├── rag/            # loaders, chunking, embeddings, vector_store, retriever, prompts
│   │   ├── llm/            # LLMProvider iface + Gemini + fake + factory
│   │   └── main.py         # app factory
│   ├── alembic/            # migrations
│   ├── tests/              # unit · integration · rag (21 tests)
│   └── pyproject.toml
├── frontend/               # Next.js app (app/, components/, lib/)
├── scripts/ingest_corpus.py
├── vector_store/           # ChromaDB persistence (gitignored)
├── docker-compose.yml · Makefile · README.md
```

---

## 🚀 Quick Start

**Prerequisites:** Python 3.11, Node 20+, a free [Gemini API key](https://aistudio.google.com/apikey) (optional — see `fake` provider).

### Local (no Docker)
```bash
# Backend
python3.11 -m venv backend/.venv
backend/.venv/bin/pip install -e ./backend
cp backend/.env.example backend/.env          # add GEMINI_API_KEY

# One-time: put the textbook PDFs in backend/data/corpus/, then ingest every role
make ingest        # = scripts/ingest_all.py (loads all 3 role corpora locally)

# Frontend
npm install --prefix frontend
cp frontend/.env.local.example frontend/.env.local
```
Run it (two terminals — or `make backend` / `make frontend`):
```bash
PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload --port 8000
npm run dev --prefix frontend
```
→ App at **http://localhost:3000**, API docs at **http://localhost:8000/docs**.
*No Postgres needed locally — it defaults to SQLite (`dev.db`).*

### Docker (full stack)
```bash
GEMINI_API_KEY=your-key docker compose up --build
# then (one-time) ingest inside the container:
docker compose exec backend python scripts/ingest_all.py
```

### No API key? Run fully offline with the deterministic provider
```bash
LLM_PROVIDER=fake PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --port 8000
```

---

## ⚙️ Configuration

All via environment variables (`backend/.env`):

| Variable | Default | Notes |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./dev.db` | Postgres in production |
| `LLM_PROVIDER` | `gemini` | `gemini` · `fake` |
| `GEMINI_API_KEY` | — | required for real generation |
| `GEMINI_MODEL` | `gemini-2.5-flash` | |
| `GEMINI_FALLBACK_MODELS` | `gemini-2.0-flash` | tried if primary is overloaded |
| `EMBEDDING_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `800` / `120` | |
| `RETRIEVAL_TOP_K` | `5` | |
| `DEFAULT_MAX_QUESTIONS` | `8` | |
| `CHROMA_PERSIST_DIR` | `./vector_store` | |

---

## 🔌 API Reference

Interactive docs at `/docs`. Base path `/api/v1`.

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | Liveness |
| `GET` | `/roles` | List active roles |
| `POST` | `/resumes/parse` | Parse a résumé → profile preview |
| `POST` | `/interviews` | Start interview (multipart: `role_slug`, `file`) |
| `GET` | `/interviews/{id}` | Interview state |
| `POST` | `/interviews/{id}/questions/next` | Generate next grounded question |
| `GET` | `/interviews/{id}/questions` | List questions |
| `POST` | `/interviews/{id}/questions/{qid}/answer` | Submit an answer |
| `POST` | `/interviews/{id}/report` | Evaluate → report |
| `GET` | `/interviews/{id}/report` | Fetch report |

---

## 🧪 Testing

```bash
make test     # or: PYTHONPATH=backend backend/.venv/bin/python -m pytest backend/tests -q
```
**21 tests** — unit (résumé extraction, difficulty curve, JSON parsing, eval helpers), RAG (chunking provenance, retriever ranking/scoring), and integration (full lifecycle + error envelopes). All run **offline** via the `fake` LLM provider and fake retrieval (no key, Postgres, MiniLM, or corpus required).

---

## 🧭 Key design decisions

- **DTOs ≠ ORM models** — the wire contract and the storage shape evolve independently; nothing leaks unintentionally.
- **Repositories ≠ services** — business logic never touches SQL, making services testable with fakes.
- **Everything external is behind an interface** — `LLMProvider`, `Embedder`, `VectorStore` → swap Gemini↔GPT, MiniLM↔other, Chroma↔FAISS without touching business logic.
- **Traceability table (`retrieval_logs`)** — proves the RAG is real and answers "why this question?".
- **Resilience** — Gemini "thinking" disabled (so reasoning tokens don't truncate JSON), retry + backoff, model fallback, and **single-call evaluation** (the report is 1 LLM call, not ~9) to respect free-tier rate limits.
- **UUID keys, JSONB for semi-structured data, evolvable `VARCHAR+CHECK` enums, query-driven indexes.**

## ⚠️ Gemini free-tier limits
Limits are **per project, not per key** (~10 req/min, ~1,500/day for 2.5-Flash, varies by region/verification — check Google AI Studio). One interview ≈ **9 calls** (8 questions + 1 report). If you hit `429`, wait ~a minute, enable billing, or use `LLM_PROVIDER=fake`.

## 🔮 Future improvements
- True SSE token streaming · multi-role corpora · auth + per-user history · analytics dashboard · async/threadpool LLM calls · answer-quality-driven difficulty adaptation.

## 📄 License
MIT (for assignment/demonstration purposes).
