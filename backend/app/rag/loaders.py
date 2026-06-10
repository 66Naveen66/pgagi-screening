"""PDF loading with light cleaning, preserving per-page text for provenance."""
import re
from dataclasses import dataclass

from app.core.exceptions import RAGError
from app.core.logging import get_logger

logger = get_logger(__name__)

# Lines we drop as boilerplate (book footer + bare page numbers).
_BOILERPLATE = re.compile(r"hundred-?page machine learning", re.IGNORECASE)
_PAGE_NUMBER = re.compile(r"^\s*\d{1,4}\s*$")


@dataclass
class LoadedPage:
    page: int
    text: str


class PDFLoader:
    """Extracts clean text per page using PyMuPDF (imported lazily)."""

    def load(self, path: str) -> list[LoadedPage]:
        import fitz  # PyMuPDF

        try:
            doc = fitz.open(path)
        except Exception as exc:
            raise RAGError(f"Could not open PDF: {path}") from exc

        pages: list[LoadedPage] = []
        try:
            for i, page in enumerate(doc, start=1):
                cleaned = self._clean(page.get_text())
                if cleaned.strip():
                    pages.append(LoadedPage(page=i, text=cleaned))
        finally:
            doc.close()

        if not pages:
            raise RAGError("No extractable text found in the PDF (is it scanned?).")
        logger.info("Loaded %d non-empty pages from %s", len(pages), path)
        return pages

    def _clean(self, text: str) -> str:
        kept = [
            line.strip()
            for line in text.splitlines()
            if line.strip() and not _PAGE_NUMBER.match(line.strip()) and not _BOILERPLATE.search(line)
        ]
        return re.sub(r"[ \t]{2,}", " ", "\n".join(kept))
