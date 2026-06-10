"""RAG orchestration: ingestion (offline) and retrieval (online).

Ingestion is **idempotent** via a file checksum: re-running on an unchanged book
is a no-op, so it's safe to wire into startup/CI. Retrieval is a thin pass-through
to the Retriever; Phase 8 layers retrieval-logging on top (per question).
"""
import hashlib
import os
from dataclasses import dataclass
from datetime import datetime, timezone

from app.core.config import settings
from app.core.logging import get_logger
from app.db.models.knowledge_base_document import KnowledgeBaseDocument
from app.db.models.role import Role
from app.domain.enums import IngestionStatus
from app.rag.chunking import Chunker
from app.rag.embeddings import Embedder
from app.rag.loaders import PDFLoader
from app.rag.retriever import RetrievedChunk, Retriever
from app.rag.vector_store import VectorStore
from app.repositories.kb_document_repo import KnowledgeBaseDocumentRepository

logger = get_logger(__name__)


@dataclass
class IngestionResult:
    num_pages: int
    num_chunks: int
    collection: str
    skipped: bool


class RAGService:
    def __init__(
        self,
        *,
        retriever: Retriever,
        vector_store: VectorStore,
        embedder: Embedder,
        kb_repo: KnowledgeBaseDocumentRepository | None = None,
        loader: PDFLoader | None = None,
        chunker: Chunker | None = None,
    ) -> None:
        self.retriever = retriever
        self.store = vector_store
        self.embedder = embedder
        self.kb_repo = kb_repo
        self.loader = loader or PDFLoader()
        self.chunker = chunker or Chunker(
            chunk_size=settings.CHUNK_SIZE, chunk_overlap=settings.CHUNK_OVERLAP
        )

    async def ingest_pdf(self, *, path: str, role: Role, title: str) -> IngestionResult:
        checksum = self._checksum(path)
        existing = await self.kb_repo.get_by_checksum(checksum) if self.kb_repo else None

        if (
            existing is not None
            and existing.status == IngestionStatus.INGESTED
            and self.store.count(role.collection_name) > 0
        ):
            logger.info("Corpus '%s' unchanged (checksum match) — skipping re-ingest", title)
            return IngestionResult(existing.num_pages or 0, existing.num_chunks or 0, role.collection_name, True)

        # 1) Load → 2) chunk → 3) embed → 4) store
        pages = self.loader.load(path)
        doc_id = checksum[:12]
        chunks = self.chunker.split(pages, doc_id=doc_id)
        logger.info("Embedding %d chunks with %s ...", len(chunks), settings.EMBEDDING_MODEL)
        embeddings = self.embedder.embed_texts([c.text for c in chunks])
        self.store.upsert(
            role.collection_name,
            ids=[c.id for c in chunks],
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[{"page": c.page, "title": title, "doc_id": doc_id} for c in chunks],
        )

        # 5) record provenance (so we know what's in the vector store and how)
        if self.kb_repo is not None:
            kb = existing or KnowledgeBaseDocument(
                role_id=role.id,
                title=title,
                source_filename=os.path.basename(path),
                collection_name=role.collection_name,
                checksum=checksum,
            )
            kb.num_pages = len(pages)
            kb.num_chunks = len(chunks)
            kb.chunk_size = settings.CHUNK_SIZE
            kb.chunk_overlap = settings.CHUNK_OVERLAP
            kb.embedding_model = settings.EMBEDDING_MODEL
            kb.status = IngestionStatus.INGESTED
            kb.ingested_at = datetime.now(timezone.utc)
            if existing is None:
                self.kb_repo.add(kb)
            await self.kb_repo.flush()

        logger.info(
            "Ingested '%s': %d pages → %d chunks → collection '%s'",
            title, len(pages), len(chunks), role.collection_name,
        )
        return IngestionResult(len(pages), len(chunks), role.collection_name, False)

    def retrieve(self, *, collection: str, query: str, top_k: int | None = None) -> list[RetrievedChunk]:
        return self.retriever.retrieve(
            collection=collection, query=query, top_k=top_k or settings.RETRIEVAL_TOP_K
        )

    @staticmethod
    def _checksum(path: str) -> str:
        digest = hashlib.sha256()
        with open(path, "rb") as fh:
            for block in iter(lambda: fh.read(65536), b""):
                digest.update(block)
        return digest.hexdigest()
