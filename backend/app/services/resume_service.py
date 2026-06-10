"""Resume parsing and profile extraction.

Two responsibilities:
1. **Text extraction** — PDF via PyMuPDF (fast), with a pdfplumber fallback for
   awkward layouts; or plain UTF-8 for text uploads.
2. **Profile extraction** — a gazetteer (dictionary) matcher that pulls
   technologies, skills, and domains from the text. This is deterministic and
   dependency-free; it can later be upgraded to NER/LLM extraction behind the
   same interface. The extracted profile drives RAG query construction (Phase 7).
"""
import io
import re

from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.schemas.resume import ParsedProfile, ResumeParseResult

logger = get_logger(__name__)

# Gazetteers: canonical label -> alias patterns (matched case-insensitively with
# alphanumeric boundaries, so "java" doesn't match "javascript" and "c++" works).
_TECHNOLOGIES: dict[str, list[str]] = {
    "Python": ["python"], "Java": ["java"], "C++": [r"c\+\+"], "Go": ["golang"],
    "JavaScript": ["javascript", "node.js", "nodejs"], "TypeScript": ["typescript"],
    "SQL": ["sql", "postgresql", "postgres", "mysql"], "PyTorch": ["pytorch", "torch"],
    "TensorFlow": ["tensorflow"], "Keras": ["keras"], "scikit-learn": ["scikit-learn", "sklearn"],
    "Pandas": ["pandas"], "NumPy": ["numpy"], "Hugging Face": ["hugging ?face", "transformers"],
    "LangChain": ["langchain"], "OpenCV": ["opencv"], "Spark": ["spark", "pyspark"],
    "FastAPI": ["fastapi"], "Flask": ["flask"], "Django": ["django"],
    "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"], "GCP": ["gcp", "google cloud"], "Azure": ["azure"],
    "MongoDB": ["mongodb", "mongo"], "Redis": ["redis"], "Git": ["git", "github", "gitlab"],
}
_SKILLS: dict[str, list[str]] = {
    "Machine Learning": ["machine learning", r"\bml\b"], "Deep Learning": ["deep learning"],
    "Neural Networks": ["neural networks?", r"\bcnn\b", r"\brnn\b"],
    "NLP": ["nlp", "natural language processing"], "Computer Vision": ["computer vision", r"\bcv\b"],
    "Reinforcement Learning": ["reinforcement learning", r"\brl\b"],
    "Supervised Learning": ["supervised learning"], "Unsupervised Learning": ["unsupervised learning"],
    "Classification": ["classification"], "Regression": ["regression"], "Clustering": ["clustering"],
    "Feature Engineering": ["feature engineering"], "Model Deployment": ["model deployment", "deploy(ed|ing)? models?"],
    "MLOps": ["mlops"], "Data Analysis": ["data analysis", "data analytics"], "Statistics": ["statistic(s|al)"],
    "Hyperparameter Tuning": ["hyperparameter", "grid search"], "Transfer Learning": ["transfer learning"],
    "Fine-tuning": ["fine.?tuning"], "RAG": ["rag", "retrieval.augmented"], "Prompt Engineering": ["prompt engineering"],
    "Time Series": ["time series"], "Recommender Systems": ["recommender", "recommendation systems?"],
}
_DOMAINS: dict[str, list[str]] = {
    "Healthcare": ["healthcare", "medical", "clinical"], "Finance": ["finance", "fintech", "banking"],
    "E-commerce": ["e-?commerce", "retail"], "Fraud Detection": ["fraud"],
    "Computer Vision": ["computer vision", "image (classification|recognition|segmentation)"],
    "NLP": ["natural language", "chatbot", "text classification"], "Robotics": ["robotics?"],
    "Autonomous Systems": ["autonomous", "self.?driving"], "Recommendation": ["recommendation", "personalization"],
}


class ResumeService:
    MAX_BYTES = 5 * 1024 * 1024  # 5 MB upload ceiling
    MIN_TEXT_CHARS = 30          # below this we assume extraction failed

    def parse(self, *, content: bytes, filename: str | None) -> ResumeParseResult:
        if not content:
            raise ValidationError("The uploaded resume is empty.")
        if len(content) > self.MAX_BYTES:
            raise ValidationError("Resume exceeds the 5 MB limit.")

        text = self._extract_text(content, filename)
        if len(text.strip()) < self.MIN_TEXT_CHARS:
            raise ValidationError(
                "Could not extract meaningful text from the resume "
                "(is it a scanned image? please upload a text-based PDF)."
            )

        profile = self._extract_profile(text)
        logger.info(
            "Parsed resume '%s': %d chars, %d tech / %d skills / %d domains",
            filename, len(text), len(profile.technologies), len(profile.skills), len(profile.domains),
        )
        return ResumeParseResult(filename=filename, text=text, profile=profile)

    # --- text extraction ---
    def _extract_text(self, content: bytes, filename: str | None) -> str:
        is_pdf = (filename or "").lower().endswith(".pdf") or content[:5] == b"%PDF-"
        if is_pdf:
            return self._extract_pdf(content)
        return content.decode("utf-8", errors="ignore")

    def _extract_pdf(self, content: bytes) -> str:
        import fitz  # PyMuPDF

        try:
            doc = fitz.open(stream=content, filetype="pdf")
        except Exception as exc:
            raise ValidationError("The PDF appears to be invalid or corrupted.") from exc
        try:
            text = "\n".join(page.get_text() for page in doc)
        finally:
            doc.close()

        if len(text.strip()) < 50:  # sparse extraction → try the layout-aware engine
            fallback = self._extract_pdf_fallback(content)
            if len(fallback.strip()) > len(text.strip()):
                text = fallback
        return text

    def _extract_pdf_fallback(self, content: bytes) -> str:
        import pdfplumber

        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                return "\n".join((page.extract_text() or "") for page in pdf.pages)
        except Exception:
            logger.warning("pdfplumber fallback failed", exc_info=True)
            return ""

    # --- profile extraction ---
    def _extract_profile(self, text: str) -> ParsedProfile:
        lowered = text.lower()
        return ParsedProfile(
            technologies=self._match(lowered, _TECHNOLOGIES),
            skills=self._match(lowered, _SKILLS),
            domains=self._match(lowered, _DOMAINS),
            raw_text_chars=len(text),
        )

    @staticmethod
    def _match(text: str, gazetteer: dict[str, list[str]]) -> list[str]:
        found: list[str] = []
        for label, patterns in gazetteer.items():
            for pat in patterns:
                # Alphanumeric boundaries so "java" != "javascript"; works for "c++" too.
                if re.search(rf"(?<![a-z0-9]){pat}(?![a-z0-9])", text):
                    found.append(label)
                    break
        return sorted(found)
