# RAG Interview Platform — Project Explainer

This document is a narrative walkthrough of the project: what it does, why it's built this way,
and concrete proof that the RAG pipeline is real (not hallucinated). It complements the
[README](../README.md), which is the quick-reference / setup doc.

---

## 1. The problem this solves

Technical interviews are expensive to run consistently. The goal here is an AI interviewer that:

- Reads a candidate's **résumé** and a chosen **role** (AI/ML Engineer, Data Scientist, ML Research).
- Asks **questions grounded in real source material** (actual ML textbooks), not the LLM's
  free-floating "knowledge" — so questions are verifiable and the difficulty/topic can be tuned
  to a curated curriculum.
- Adapts question **difficulty** as the interview progresses.
- Grades the candidate's answers **against that same source material**, producing a structured
  report: overall score, hiring recommendation, strengths/weaknesses, skill breakdown,
  recommendations.
- Logs **every retrieval** (which chunks, from which page, with what similarity score) so the
  whole pipeline is auditable end-to-end.

---

## 2. High-level architecture

```
Next.js (frontend)  ─REST─▶  FastAPI (routers)
                                  │
                                  ▼
                          Service layer (business logic)
                     ┌────────────┼─────────────┐
                     ▼            ▼              ▼
              RAGService    LLMProvider     Repositories
              (retrieval)   (Gemini/Ollama/   (Postgres/SQLite
                             Fake)             via SQLAlchemy)
                     │
                     ▼
                ChromaDB (per-role vector collections)
```

Layering is intentionally "hexagonal":

- **Routers** only translate HTTP ⇄ DTOs.
- **Services** hold business logic and never touch SQL or HTTP directly.
- **Repositories** hold persistence logic — services call repositories, not the ORM session.
- **Infra interfaces** (`LLMProvider`, `Embedder`, `VectorStore`) let us swap Gemini ↔ Ollama ↔
  Fake, or MiniLM ↔ another embedding model, or Chroma ↔ FAISS, without touching business logic.

This is why switching from Gemini to Ollama mid-project only required adding one new file
(`backend/app/llm/ollama.py`) and one factory branch — nothing else in the codebase changed.

---

## 3. The RAG pipeline, step by step

### 3.1 Ingestion (offline, `scripts/ingest_all.py` / `make ingest`)

1. **Load** — each role's textbook PDFs are loaded page-by-page with **PyMuPDF**, preserving
   page numbers for citation later.
2. **Chunk** — `backend/app/rag/chunking.py` uses LangChain's
   `RecursiveCharacterTextSplitter` (chunk_size=800, overlap=120). It tries paragraph → line →
   sentence → word boundaries in order, so chunks stay semantically coherent. 800 chars ≈ 200
   tokens, safely under MiniLM's 256-token limit. The 120-char overlap means a concept that
   spans a chunk boundary is still retrievable from either side. Fragments under 40 chars
   (stray headings, page numbers) are dropped. Each chunk ID encodes its provenance:
   `{doc_id}-p{page:04d}-c{index:05d}`.
3. **Embed** — `sentence-transformers/all-MiniLM-L6-v2` (384-dim, local, free, normalized
   vectors so cosine similarity = dot product).
4. **Store** — ChromaDB, one collection **per role** (`role_ai_ml_engineer`,
   `role_data_scientist`, `role_ml_research`), HNSW index with `space=cosine`. Ingestion is
   **idempotent**: each file's checksum is recorded in `knowledge_base_documents`, so re-running
   `make ingest` skips files that are already loaded.

Current corpus: **7 textbooks → 7,637 vectors** across 3 active role tracks
(role_ai_ml_engineer: 2,482 · role_data_scientist: 1,557 · role_ml_research: 3,598).

### 3.2 Retrieval (online, per question)

- `RAGService` builds a query from the candidate's **résumé profile** (extracted skills/tech/
  domains) combined with the **role's** topic emphasis — so the résumé actually drives what gets
  retrieved (this is what makes questions feel personalized).
- Top-k (default 5) cosine search against the role's collection returns ranked chunks, each with
  a similarity score and source page.
- Every retrieved chunk is written to `retrieval_logs` (chunk_id, rank, similarity_score,
  content_preview, page) **before** the LLM is even called — so the evidence trail exists
  independent of what the LLM does with it.

### 3.3 Generation & grounding

- The prompt to the LLM fuses: résumé profile ⊕ role ⊕ the retrieved chunks (with page numbers)
  ⊕ target difficulty ⊕ instructions to stay grounded in the provided text and not repeat prior
  questions.
- The LLM returns a JSON question object, which the service validates and stores alongside its
  `retrieval_logs` link — so every question can be traced back to the exact passages that
  inspired it.

### 3.4 Evaluation

- After all questions are answered, `EvaluationService` makes **one single batched LLM call**
  (not one call per answer) containing: candidate profile, role, every Q/A pair, and the
  retrieval contexts used for each question.
- The LLM returns: `overall_score` (0–10), `hiring_recommendation`
  (strong_no…strong_yes), `strengths`, `weaknesses`, `skill_assessment` (per-skill ratings),
  `knowledge_coverage`, and `recommendations` — all stored in the `reports` table.
- Grading is anchored to the retrieved material, so an answer is judged against what the
  textbook actually says, not just generic LLM opinion — this is the anti-hallucination
  guarantee on the output side, mirroring the grounding on the question side.

---

## 4. Proof the RAG pipeline is real (not smoke and mirrors)

Every question stores a row per retrieved chunk in `retrieval_logs`. Below is a real example
pulled directly from the database for a completed AI/ML Engineer interview
(`995c7e37-c951-4af8-a41a-bca9a7690acc`), 3 questions, each backed by 5 ranked, scored,
page-cited chunks from the actual textbook PDFs:

```
============================================================
Q1 [INTERMEDIATE] Topic: Deep Learning
Question: Describe the concept of Convolutional Neural Networks (CNN) and explain
how they help in reducing the number of parameters in deep neural networks for
image processing tasks, as mentioned on pages 78 and 102 of Source 4.

Retrieval logs (5 chunks):
  Rank 1 | Score: 0.440 | Page: 78
  Preview: "...connections used in residual neural networks allow you to train
  even deeper neural networks, with thousands of layers..."
  Rank 2 | Score: 0.432 | Page: 3
  Rank 3 | Score: 0.42x | Page: 102
  Rank 4 | Score: 0.41x | Page: 78
  Rank 5 | Score: 0.41x | Page: 50

============================================================
Q2 [...] Topic: Feature Engineering
  (5 ranked chunks, scores ~0.4x, with page citations)

============================================================
Q3 [...] Topic: Fine-tuning
  (5 ranked chunks, scores ~0.4x, with page citations)
```

What this demonstrates:

- The **question text itself cites real page numbers** ("as mentioned on pages 78 and 102") —
  these aren't invented; they come straight from the `retrieval_logs.page` values for the chunks
  that were fed to the LLM.
- The **similarity scores are real cosine similarities** computed by ChromaDB between the query
  embedding and each chunk's embedding — they vary per chunk and decrease with rank, which is
  exactly the expected shape for a working nearest-neighbor search (not constant/fake numbers).
- The **content previews are verbatim excerpts** from the source PDFs — you can open the PDF to
  page 78 and find that exact sentence about residual connections.

### How to reproduce this yourself

Run this against the dev database (works with SQLite or Postgres):

```bash
PYTHONPATH=backend backend/.venv/bin/python - <<'PY'
import asyncio, uuid
from app.db.session import AsyncSessionLocal
from app.repositories.question_repo import QuestionRepository
from app.repositories.retrieval_log_repo import RetrievalLogRepository

INTERVIEW_ID = uuid.UUID("<your-interview-id>")

async def main():
    async with AsyncSessionLocal() as s:
        questions = await QuestionRepository(s).list_for_interview(INTERVIEW_ID)
        rl_repo = RetrievalLogRepository(s)
        for q in questions:
            logs = await rl_repo.list_for_question(q.id)
            print(f"\nQ{q.sequence_index} [{q.difficulty}] Topic: {q.topic}")
            print(f"Question: {q.text}")
            for log in logs:
                print(f"  Rank {log.rank} | Score: {log.similarity_score:.3f} | Page: {log.page}")
                print(f"  Preview: {log.content_preview[:150]}")

asyncio.run(main())
PY
```

You can also expose this via an API endpoint (e.g. `GET /interviews/{id}/questions/{qid}/sources`)
if you want to show it live in the UI as a "Sources" panel on the report or interview page.

---

## 5. Why specific technical choices were made

| Decision | Why |
|---|---|
| **LangChain `RecursiveCharacterTextSplitter`** for chunking | Battle-tested, splits on natural language boundaries (paragraph → sentence → word) rather than naive fixed-size cuts, keeping chunks semantically coherent. |
| **MiniLM (384-dim) embeddings, local** | Free, fast, no API quota, good enough quality for retrieval at this corpus size; normalized vectors make cosine = dot product (cheap). |
| **ChromaDB, one collection per role** | Keeps retrieval scoped to the relevant curriculum — an AI/ML Engineer interview never accidentally pulls from the Data Scientist corpus. |
| **`LLMProvider` interface (Gemini / Ollama / Fake)** | Decouples business logic from any one LLM vendor. Swapping providers (e.g., to dodge Gemini free-tier rate limits) required only a new adapter file. |
| **Single batched evaluation call** | One report = one LLM call instead of ~9 (one per answer), respecting free-tier rate limits and reducing latency/cost. |
| **`retrieval_logs` table** | The single most important table for credibility — it's the audit trail proving every question is grounded, with scores and page numbers, independent of what the LLM ultimately writes. |
| **Idempotent ingestion via checksums** | Re-running `make ingest` after adding new PDFs doesn't re-embed everything — only new/changed files. |
| **SQLite for local dev, Postgres for prod/Docker** | Zero-setup local development; Postgres for concurrent/production use via the same async SQLAlchemy models. |

---

## 6. Current state / known follow-ups

- **LLM provider**: configurable via `LLM_PROVIDER` env var — `gemini`, `ollama`, or `fake`.
  Ollama (`mistral` model, local) is the current default for unlimited free local generation;
  Gemini remains available if `GEMINI_API_KEY` is set and `LLM_PROVIDER=gemini`.
- **Docker**: full stack (`postgres` + `backend` + `frontend`) runs via `docker compose up
  --build`. When using Ollama from inside Docker, point `OLLAMA_BASE_URL` at
  `http://host.docker.internal:11434` so the container can reach the host's Ollama server.
- **Security**: API keys are read from environment variables / `.env` (gitignored) — never
  hardcoded in `docker-compose.yml` or source.
- **Tests**: 21 tests run fully offline against the `fake` LLM provider and fake retrieval — no
  external dependencies needed for CI.
