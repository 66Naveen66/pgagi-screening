"""Lightweight test doubles so tests never load MiniLM, ChromaDB, or the corpus."""
from app.rag.retriever import RetrievedChunk


class FakeRetriever:
    """Returns deterministic grounded chunks without touching the vector store."""

    def retrieve(self, *, collection: str, query: str, top_k: int) -> list[RetrievedChunk]:
        n = min(top_k, 3)
        return [
            RetrievedChunk(
                chunk_id=f"chunk-{i}",
                text=f"Reference material excerpt {i} relevant to: {query[:40]}",
                score=round(0.6 - i * 0.07, 4),
                page=10 + i,
                rank=i + 1,
            )
            for i in range(n)
        ]


class FakeEmbedder:
    def embed_texts(self, texts):
        return [[0.0] * 384 for _ in texts]

    def embed_query(self, text):
        return [0.0] * 384

    @property
    def dimension(self) -> int:
        return 384


class FakeVectorStore:
    def upsert(self, *args, **kwargs):
        pass

    def query(self, *args, **kwargs):
        return []

    def count(self, *args, **kwargs):
        return 0
