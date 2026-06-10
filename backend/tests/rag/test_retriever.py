"""RAG tests: retriever ranking + cosine-similarity score conversion."""
from app.rag.retriever import Retriever
from app.rag.vector_store import QueryHit


class _Embedder:
    def embed_query(self, text):
        return [0.1, 0.2, 0.3]

    def embed_texts(self, texts):
        return [[0.0] * 3 for _ in texts]

    @property
    def dimension(self):
        return 3


class _Store:
    def query(self, collection, *, embedding, top_k):
        return [
            QueryHit(chunk_id=f"c{i}", document=f"doc {i}", metadata={"page": i + 1}, distance=0.1 * i)
            for i in range(top_k)
        ]

    def upsert(self, *a, **k):
        pass

    def count(self, *a, **k):
        return 0


def test_retriever_ranks_and_scores():
    chunks = Retriever(_Embedder(), _Store()).retrieve(collection="x", query="q", top_k=3)
    assert [c.rank for c in chunks] == [1, 2, 3]
    # score = 1 - distance; distances 0.0, 0.1, 0.2 → 1.0, 0.9, 0.8
    assert chunks[0].score == 1.0
    assert round(chunks[1].score, 1) == 0.9
    assert chunks[0].page == 1
