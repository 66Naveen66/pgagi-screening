"""RAG tests: chunking preserves page provenance and drops tiny fragments."""
from app.rag.chunking import Chunker
from app.rag.loaders import LoadedPage


def test_chunker_preserves_pages_and_sizes():
    pages = [
        LoadedPage(page=1, text="Machine learning is a broad field. " * 60),
        LoadedPage(page=2, text="Deep learning uses neural networks. " * 60),
    ]
    chunks = Chunker(chunk_size=200, chunk_overlap=40).split(pages, doc_id="doc")
    assert len(chunks) > 2
    assert all(c.page in (1, 2) for c in chunks)
    assert all(len(c.text) >= 40 for c in chunks)          # tiny fragments dropped
    assert chunks[0].id.startswith("doc-p0001")            # provenance in the id


def test_chunker_drops_tiny_fragments():
    chunks = Chunker(chunk_size=200, chunk_overlap=20).split(
        [LoadedPage(page=1, text="short")], doc_id="d"
    )
    assert chunks == []
