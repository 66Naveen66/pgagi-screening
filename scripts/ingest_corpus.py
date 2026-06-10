"""Offline corpus ingestion CLI.

Loads a role's textbook PDF, chunks + embeds it, stores vectors in ChromaDB, and
records ingestion provenance in the database. Idempotent (checksum-based).

Usage:
    PYTHONPATH=backend python scripts/ingest_corpus.py \
        --role ai-ml-engineer \
        --pdf /path/to/book.pdf \
        --title "The Hundred-Page Machine Learning Book"
"""
import argparse
import asyncio
import sys
from pathlib import Path

# Make `app` importable in both the repo layout (scripts/ beside backend/) and
# inside the container (scripts/ beside app/).
_here = Path(__file__).resolve().parent
for _candidate in (_here.parent / "backend", _here.parent, _here):
    if (_candidate / "app").is_dir():
        sys.path.insert(0, str(_candidate))
        break

from app.core.logging import get_logger, setup_logging  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import AsyncSessionLocal, engine  # noqa: E402
from app.rag.embeddings import get_embedder  # noqa: E402
from app.rag.retriever import get_retriever  # noqa: E402
from app.rag.vector_store import get_vector_store  # noqa: E402
from app.repositories.kb_document_repo import KnowledgeBaseDocumentRepository  # noqa: E402
from app.repositories.role_repo import RoleRepository  # noqa: E402
from app.services.rag_service import RAGService  # noqa: E402
from app.services.role_service import RoleService  # noqa: E402

logger = get_logger("ingest")


async def main(role_slug: str, pdf: str, title: str) -> None:
    setup_logging()
    if not Path(pdf).exists():
        raise SystemExit(f"PDF not found: {pdf}")

    # Ensure schema + roles exist (dev convenience; prod uses Alembic).
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as session:
        await RoleService(RoleRepository(session)).ensure_defaults()
        await session.commit()

        role = await RoleRepository(session).get_by_slug(role_slug)
        if role is None:
            raise SystemExit(f"Role '{role_slug}' not found")

        rag = RAGService(
            retriever=get_retriever(),
            vector_store=get_vector_store(),
            embedder=get_embedder(),
            kb_repo=KnowledgeBaseDocumentRepository(session),
        )
        result = await rag.ingest_pdf(path=pdf, role=role, title=title)
        await session.commit()

    await engine.dispose()
    verb = "SKIPPED (unchanged)" if result.skipped else "COMPLETE"
    print(
        f"\n✅ Ingestion {verb}: {result.num_pages} pages → {result.num_chunks} chunks "
        f"→ collection '{result.collection}'"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest a role's corpus PDF into the RAG store.")
    parser.add_argument("--role", required=True, help="Role slug, e.g. ai-ml-engineer")
    parser.add_argument("--pdf", required=True, help="Path to the corpus PDF")
    parser.add_argument("--title", default="Corpus document", help="Human-readable document title")
    args = parser.parse_args()
    asyncio.run(main(args.role, args.pdf, args.title))
