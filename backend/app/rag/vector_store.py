"""Vector store abstraction + ChromaDB adapter.

Per-role collections (one per ``role.collection_name``) keep retrieval scoped to
the right corpus. Cosine space pairs with our normalized embeddings. chromadb is
imported lazily inside the adapter so importing this module (e.g. during app
startup) stays cheap.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class QueryHit:
    chunk_id: str
    document: str
    metadata: dict
    distance: float  # cosine distance (0 = identical)


class VectorStore(ABC):
    @abstractmethod
    def upsert(self, collection: str, *, ids, embeddings, documents, metadatas) -> None: ...

    @abstractmethod
    def query(self, collection: str, *, embedding: list[float], top_k: int) -> list[QueryHit]: ...

    @abstractmethod
    def count(self, collection: str) -> int: ...


class ChromaVectorStore(VectorStore):
    def __init__(self, persist_dir: str) -> None:
        import chromadb

        self._client = chromadb.PersistentClient(path=persist_dir)
        logger.info("ChromaDB persistent client ready at %s", persist_dir)

    def _collection(self, name: str):
        return self._client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})

    def upsert(self, collection: str, *, ids, embeddings, documents, metadatas) -> None:
        self._collection(collection).upsert(
            ids=ids, embeddings=embeddings, documents=documents, metadatas=metadatas
        )

    def query(self, collection: str, *, embedding: list[float], top_k: int) -> list[QueryHit]:
        res = self._collection(collection).query(
            query_embeddings=[embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        return [
            QueryHit(chunk_id=cid, document=doc, metadata=meta or {}, distance=float(dist))
            for cid, doc, meta, dist in zip(
                res["ids"][0], res["documents"][0], res["metadatas"][0], res["distances"][0]
            )
        ]

    def count(self, collection: str) -> int:
        return self._collection(collection).count()


@lru_cache
def get_vector_store() -> VectorStore:
    return ChromaVectorStore(settings.chroma_persist_dir)
