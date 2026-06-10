"""LLM provider abstraction.

Business logic depends only on this interface, never on a vendor SDK — so we can
swap Gemini↔OpenAI↔local, or inject a fake in tests, without touching services.
"""
from abc import ABC, abstractmethod

from app.core.exceptions import ExternalServiceError


class LLMProvider(ABC):
    name: str = "base"

    @abstractmethod
    def generate(
        self,
        *,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        json_mode: bool = False,
    ) -> str:
        """Return the model's text completion for the given system + user prompt."""


class UnconfiguredProvider(LLMProvider):
    """Stand-in used when no credentials are configured.

    The app still boots and serves docs/health/roles; only endpoints that
    actually call the LLM fail — with a clear, actionable message.
    """

    def __init__(self, name: str) -> None:
        self.name = name

    def generate(self, **_kwargs) -> str:
        raise ExternalServiceError(
            f"LLM provider '{self.name}' is not configured. "
            "Set GEMINI_API_KEY in the environment to enable question generation."
        )
