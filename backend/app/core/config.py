"""Application configuration.

Every setting is read from environment variables (or a local ``.env`` file)
through pydantic-settings. Defaults are dev-friendly so the app imports and runs
without a ``.env`` present; production overrides them via real environment
variables. This satisfies the brief's "configuration through environment
variables" requirement and keeps secrets out of source control.
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve paths against the repo layout so the app behaves identically whether
# uvicorn is launched from the repo root or from backend/.
_BACKEND_DIR = Path(__file__).resolve().parents[2]   # .../backend
_REPO_ROOT = _BACKEND_DIR.parent                     # repo root


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application ---
    APP_NAME: str = "RAG Interview Platform API"
    ENV: Literal["dev", "test", "prod"] = "dev"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    LOG_LEVEL: str = "INFO"

    # --- CORS (stored as a comma-separated string; exposed as a list below) ---
    CORS_ORIGINS: str = "http://localhost:3000"

    # --- Database ---
    DATABASE_URL: str = "postgresql+asyncpg://raginterview:raginterview@localhost:5432/raginterview"

    # --- RAG / vector store ---
    CHROMA_PERSIST_DIR: str = "./vector_store"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    CHUNK_SIZE: int = 800          # characters; ~200 tokens — under MiniLM's 256-token cap
    CHUNK_OVERLAP: int = 120       # characters carried between chunks to preserve context
    RETRIEVAL_TOP_K: int = 5

    # --- LLM ---
    LLM_PROVIDER: Literal["gemini", "openai", "ollama", "fake"] = "gemini"
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-2.5-flash"
    # Comma-separated models tried (in order) if the primary is overloaded (503/429).
    GEMINI_FALLBACK_MODELS: str = "gemini-2.0-flash"
    OLLAMA_MODEL: str = "mistral"  # or: "neural-chat", "llama2", etc.
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_TEMPERATURE: float = 0.4
    LLM_MAX_OUTPUT_TOKENS: int = 2048

    # --- Interview ---
    DEFAULT_MAX_QUESTIONS: int = 8

    # --- Auth (stretch) ---
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24

    @property
    def cors_origins(self) -> list[str]:
        """CORS origins as a list (parsed from the comma-separated env value)."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def chroma_persist_dir(self) -> str:
        """Absolute ChromaDB path (relative values resolve against the repo root),
        so ingestion and the API always point at the same vector store."""
        path = Path(self.CHROMA_PERSIST_DIR)
        return str(path if path.is_absolute() else _REPO_ROOT / path)

    @property
    def gemini_fallback_models(self) -> list[str]:
        return [m.strip() for m in self.GEMINI_FALLBACK_MODELS.split(",") if m.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (parsed once per process)."""
    return Settings()


# Module-level singleton for convenient imports: ``from app.core.config import settings``
settings = get_settings()
