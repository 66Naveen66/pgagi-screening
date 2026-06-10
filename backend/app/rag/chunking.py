"""Pure-Python recursive character chunker — no LangChain dependency.

Splits on the largest natural boundary first (paragraph → line → sentence →
word → character), keeping chunks semantically coherent. Splits per page so
every chunk records its source page for citations. Overlap carries context
across boundaries so concepts split between chunks are retrievable from either.
"""
from dataclasses import dataclass

from app.core.logging import get_logger
from app.rag.loaders import LoadedPage

logger = get_logger(__name__)

# Separators tried in order — largest natural boundary first.
_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]


@dataclass
class Chunk:
    id: str
    text: str
    page: int
    index: int


def _split_text(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Recursive character splitter (pure Python, mirrors LangChain behaviour)."""

    def _recursive(text: str, separators: list[str]) -> list[str]:
        sep = separators[0]
        next_seps = separators[1:]

        # Split on the current separator.
        splits = text.split(sep) if sep else list(text)

        chunks: list[str] = []
        current = ""
        for part in splits:
            candidate = (current + sep + part) if current else part
            if len(candidate) <= chunk_size:
                current = candidate
            else:
                # Current bucket is full — flush it.
                if current:
                    chunks.append(current)
                # If the part itself exceeds chunk_size, recurse with finer separators.
                if len(part) > chunk_size and next_seps:
                    chunks.extend(_recursive(part, next_seps))
                    current = ""
                else:
                    current = part
        if current:
            chunks.append(current)
        return chunks

    raw = _recursive(text, _SEPARATORS)

    # Apply overlap: for each chunk beyond the first, prepend the tail of the
    # previous chunk up to chunk_overlap characters.
    if chunk_overlap <= 0 or len(raw) <= 1:
        return raw

    result = [raw[0]]
    for i in range(1, len(raw)):
        tail = result[-1][-chunk_overlap:]
        result.append((tail + " " + raw[i]).strip() if tail else raw[i])
    return result


class Chunker:
    def __init__(self, *, chunk_size: int, chunk_overlap: int) -> None:
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, pages: list[LoadedPage], *, doc_id: str) -> list[Chunk]:
        chunks: list[Chunk] = []
        for pg in pages:
            for piece in _split_text(pg.text, self.chunk_size, self.chunk_overlap):
                piece = piece.strip()
                if len(piece) < 40:   # drop tiny fragments (headings, stray tokens)
                    continue
                index = len(chunks)
                chunks.append(
                    Chunk(
                        id=f"{doc_id}-p{pg.page:04d}-c{index:05d}",
                        text=piece,
                        page=pg.page,
                        index=index,
                    )
                )
        logger.info(
            "Split %d pages into %d chunks (size=%d, overlap=%d)",
            len(pages), len(chunks), self.chunk_size, self.chunk_overlap,
        )
        return chunks
