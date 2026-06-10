"""Ollama LLM provider — local, offline, unlimited inference."""
import asyncio
import re
from functools import partial

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.llm.base import LLMProvider

logger = get_logger(__name__)


class OllamaProvider(LLMProvider):
    """Ollama running locally (default: http://localhost:11434).

    Uses a sync httpx client run inside asyncio's threadpool so the
    FastAPI event loop is never blocked during the (slow) LLM call.
    """

    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "mistral") -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.Client(timeout=300)

    # ------------------------------------------------------------------
    # Interface implementation
    # ------------------------------------------------------------------

    def generate(
        self,
        *,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        json_mode: bool = False,
    ) -> str:
        """Blocking generate — called via run_in_executor from the async path."""
        prompt = f"{system}\n\n{user}"
        if json_mode:
            prompt += "\n\nIMPORTANT: Respond with valid JSON only. No markdown, no explanation."

        logger.info("Ollama (%s) generating...", self.model)
        resp = self._client.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": temperature or settings.LLM_TEMPERATURE},
            },
        )
        resp.raise_for_status()
        text = resp.json().get("response", "").strip()
        logger.info("Ollama response: %d chars", len(text))

        if json_mode:
            text = self._extract_json(text)
        return text

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def is_configured(self) -> bool:
        try:
            r = self._client.get(f"{self.base_url}/api/tags", timeout=3)
            data = r.json()
            models = [m["name"] for m in data.get("models", [])]
            if not models:
                logger.warning(
                    "Ollama is running but NO models are downloaded. "
                    "Run: ollama pull mistral"
                )
                return False
            if not any(self.model in m for m in models):
                logger.warning(
                    "Model '%s' not found in Ollama. Available: %s. "
                    "Run: ollama pull %s",
                    self.model, models, self.model,
                )
                return False
            return True
        except Exception as exc:
            logger.warning("Ollama not reachable at %s: %s", self.base_url, exc)
            return False

    @staticmethod
    def _extract_json(text: str) -> str:
        # Strip markdown code fences
        text = re.sub(r"```(?:json)?\s*", "", text).strip().rstrip("`").strip()
        # Extract first {...} or [...]
        for pattern in (r'\{.*\}', r'\[.*\]'):
            m = re.search(pattern, text, re.DOTALL)
            if m:
                return m.group(0)
        return text
