"""Chunking via RecursiveCharacterTextSplitter, preserving page provenance.

Why *recursive* character splitting: it tries to split on the largest natural
boundary first (paragraph → line → sentence → word), so chunks stay semantically
coherent instead of cutting mid-sentence. We split **per page** so every chunk
records the page it came from (clean citations in retrieval logs). Overlap
carries a little context across chunk boundaries so a concept split across two
chunks is still retrievable from either.
"""
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.core.logging import get_logger
from app.rag.loaders import LoadedPage

logger = get_logger(__name__)


@dataclass
class Chunk:
    id: str
    text: str
    page: int
    index: int


class Chunker:
    def __init__(self, *, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def split(self, pages: list[LoadedPage], *, doc_id: str) -> list[Chunk]:
        chunks: list[Chunk] = []
        for pg in pages:
            for piece in self._splitter.split_text(pg.text):
                piece = piece.strip()
                if len(piece) < 40:  # drop tiny fragments (headings, stray tokens)
                    continue
                index = len(chunks)
                chunks.append(
                    Chunk(id=f"{doc_id}-p{pg.page:04d}-c{index:05d}", text=piece, page=pg.page, index=index)
                )
        logger.info(
            "Split %d pages into %d chunks (size=%d, overlap=%d)",
            len(pages), len(chunks), self.chunk_size, self.chunk_overlap,
        )
        return chunks
