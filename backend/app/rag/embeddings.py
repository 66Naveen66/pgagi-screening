"""Embedding model abstraction.

Default implementation: sentence-transformers ``all-MiniLM-L6-v2`` — local, free,
CPU-friendly, 384-dimensional. ``normalize_embeddings=True`` makes vectors unit
length, so cosine similarity reduces to a dot product and pairs cleanly with
Chroma's cosine space. The model is loaded lazily and cached, so the heavy import
and the ~90 MB download happen only on first real use, never at app import.
"""
from abc import ABC, abstractmethod
from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class Embedder(ABC):
    @abstractmethod
    def embed_texts(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    def embed_query(self, text: str) -> list[float]: ...

    @property
    @abstractmethod
    def dimension(self) -> int: ...


class MiniLMEmbedder(Embedder):
    def __init__(self, model_name: str) -> None:
        self._model_name = model_name
        self._model = None  # lazy

    @property
    def _st(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("Loading embedding model '%s' (first use may download ~90MB)...", self._model_name)
            self._model = SentenceTransformer(self._model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = self._st.encode(
            texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False
        )
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        return self._st.encode([text], normalize_embeddings=True, show_progress_bar=False)[0].tolist()

    @property
    def dimension(self) -> int:
        return int(self._st.get_sentence_embedding_dimension())


@lru_cache
def get_embedder() -> Embedder:
    return MiniLMEmbedder(settings.EMBEDDING_MODEL)
