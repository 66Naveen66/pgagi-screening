"""Retriever: embed the query, run top-k similarity search, return ranked chunks.

Scores are cosine **similarity** (``1 - distance``), so higher = more relevant —
the intuitive direction for logging and for showing in the UI.
"""
from dataclasses import dataclass
from functools import lru_cache

from app.core.logging import get_logger
from app.rag.embeddings import Embedder, get_embedder
from app.rag.vector_store import VectorStore, get_vector_store

logger = get_logger(__name__)


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    score: float        # cosine similarity in ~[0, 1]; higher = closer
    page: int | None
    rank: int           # 1 = best


class Retriever:
    def __init__(self, embedder: Embedder, store: VectorStore) -> None:
        self.embedder = embedder
        self.store = store

    def retrieve(self, *, collection: str, query: str, top_k: int) -> list[RetrievedChunk]:
        embedding = self.embedder.embed_query(query)
        hits = self.store.query(collection, embedding=embedding, top_k=top_k)
        chunks = [
            RetrievedChunk(
                chunk_id=hit.chunk_id,
                text=hit.document,
                score=round(1.0 - hit.distance, 4),
                page=hit.metadata.get("page"),
                rank=rank,
            )
            for rank, hit in enumerate(hits, start=1)
        ]
        logger.info(
            "Retrieved %d chunks (top score=%.3f) for query: %.60s",
            len(chunks), chunks[0].score if chunks else 0.0, query,
        )
        return chunks


@lru_cache
def get_retriever() -> Retriever:
    return Retriever(get_embedder(), get_vector_store())
