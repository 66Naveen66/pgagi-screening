"""Selects the configured LLM provider (cached per process)."""
from functools import lru_cache

from app.core.config import settings
from app.core.logging import get_logger
from app.llm.base import LLMProvider, UnconfiguredProvider

logger = get_logger(__name__)


@lru_cache
def get_llm_provider() -> LLMProvider:
    provider = settings.LLM_PROVIDER
    if provider == "fake":
        from app.llm.fake import FakeLLMProvider

        return FakeLLMProvider()
    if provider == "gemini":
        if not settings.GEMINI_API_KEY:
            logger.warning("GEMINI_API_KEY not set — question generation will error until configured.")
            return UnconfiguredProvider("gemini")
        from app.llm.gemini import GeminiProvider

        return GeminiProvider(
            api_key=settings.GEMINI_API_KEY,
            model=settings.GEMINI_MODEL,
            fallback_models=settings.gemini_fallback_models,
        )
    if provider == "ollama":
        from app.llm.ollama import OllamaProvider

        return OllamaProvider(
            base_url=settings.OLLAMA_BASE_URL,
            model=settings.OLLAMA_MODEL,
        )

    logger.warning("Unsupported LLM_PROVIDER '%s'; using unconfigured stub.", provider)
    return UnconfiguredProvider(provider)
