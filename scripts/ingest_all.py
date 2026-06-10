"""Ingest the full role corpus (all provided textbooks) into ChromaDB.

Books are read from ``backend/data/corpus/``. Edit ``CORPUS`` below if your
filenames differ. Idempotent — books already ingested (by file checksum) are
skipped, so this is safe to re-run.

    PYTHONPATH=backend python scripts/ingest_all.py     # or: make ingest
"""
import asyncio
import sys
from pathlib import Path

# Make `app` importable in both the repo layout and inside the container.
_here = Path(__file__).resolve().parent
for _candidate in (_here.parent / "backend", _here.parent, _here):
    if (_candidate / "app").is_dir():
        sys.path.insert(0, str(_candidate))
        break

from app.core.logging import setup_logging  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import AsyncSessionLocal, engine  # noqa: E402
from app.rag.embeddings import get_embedder  # noqa: E402
from app.rag.retriever import get_retriever  # noqa: E402
from app.rag.vector_store import get_vector_store  # noqa: E402
from app.repositories.kb_document_repo import KnowledgeBaseDocumentRepository  # noqa: E402
from app.repositories.role_repo import RoleRepository  # noqa: E402
from app.services.rag_service import RAGService  # noqa: E402
from app.services.role_service import RoleService  # noqa: E402

CORPUS_DIR = Path(__file__).resolve().parent.parent / "backend" / "data" / "corpus"

# (role slug, filename in backend/data/corpus/, human-readable title)
CORPUS = [
    ("ai-ml-engineer", "2019BurkovTheHundred-pageMachineLearning.pdf", "The Hundred-Page Machine Learning Book"),
    ("ai-ml-engineer", "MachineLearningTomMitchell.pdf", "Machine Learning (Tom Mitchell)"),
    ("ai-ml-engineer", "Machine Learning For Absolute Beginners.pdf", "ML for Absolute Beginners"),
    ("data-scientist", "Introduction to Machine Learning with Python ( PDFDrive.com )-min.pdf", "Introduction to ML with Python"),
    ("data-scientist", "Master Machine Learning Algorithms - Discover how they work and Implement Them From Scratch by Jason Brownlee (z-lib.org).pdf", "Master ML Algorithms (Brownlee)"),
    ("ml-research", "Bishop-Pattern-Recognition-and-Machine-Learning-2006.pdf", "Pattern Recognition and ML (Bishop)"),
    ("ml-research", "Artificial Intelligence, Machine Learning, and Deep Learning.pdf", "AI, ML & Deep Learning"),
]


async def main() -> None:
    setup_logging()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as session:
        await RoleService(RoleRepository(session)).ensure_defaults()
        await session.commit()

    embedder, store, retriever = get_embedder(), get_vector_store(), get_retriever()
    for slug, filename, title in CORPUS:
        path = CORPUS_DIR / filename
        if not path.exists():
            print(f"  [MISSING] {filename}  → place it in backend/data/corpus/")
            continue
        async with AsyncSessionLocal() as session:
            role = await RoleRepository(session).get_by_slug(slug)
            if role is None:
                print(f"  [SKIP]    unknown role '{slug}'")
                continue
            rag = RAGService(
                retriever=retriever, vector_store=store, embedder=embedder,
                kb_repo=KnowledgeBaseDocumentRepository(session),
            )
            result = await rag.ingest_pdf(path=str(path), role=role, title=title)
            await session.commit()
            tag = "skipped" if result.skipped else "OK"
            print(f"  [{tag:<7}] {slug:<16} {title:<36} {result.num_pages:>4}p / {result.num_chunks:>5} chunks")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
