"""Gemini adapter using the current `google-genai` SDK.

The SDK is imported lazily so the package is only required when Gemini is actually
used (tests use the fake provider and need no key or SDK).

Resilience:
- transient upstream errors (503/429/5xx) are retried with exponential backoff;
- if the primary model stays overloaded we fail over to configured fallback model(s);
- Gemini 2.5 "thinking" is disabled so hidden reasoning tokens never truncate the
  structured answer.
"""
import random
import time

from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.core.logging import get_logger
from app.llm.base import LLMProvider

logger = get_logger(__name__)

# Substrings signalling a transient, retryable upstream condition.
_RETRYABLE_SIGNALS = (
    "503", "unavailable", "429", "resource_exhausted",
    "500", "internal", "overloaded", "deadline", "timeout",
)
_MAX_ATTEMPTS = 3


class GeminiProvider(LLMProvider):
    name = "gemini"

    def __init__(self, *, api_key: str, model: str, fallback_models: list[str] | None = None) -> None:
        from google import genai

        self._client = genai.Client(api_key=api_key)
        # Primary first, then any distinct fallbacks (tried if the primary is overloaded).
        self._models = [model] + [m for m in (fallback_models or []) if m and m != model]

    def generate(
        self,
        *,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        json_mode: bool = False,
    ) -> str:
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature if temperature is not None else settings.LLM_TEMPERATURE,
            max_output_tokens=max_output_tokens or settings.LLM_MAX_OUTPUT_TOKENS,
            response_mime_type="application/json" if json_mode else "text/plain",
            # Gemini 2.5 Flash is a *thinking* model: hidden reasoning tokens count against
            # max_output_tokens and can truncate the answer. We don't need chain-of-thought
            # to write a question, so disable thinking for direct, complete, faster output.
            thinking_config=types.ThinkingConfig(thinking_budget=0),
        )

        last_exc: Exception | None = None
        for model in self._models:
            for attempt in range(_MAX_ATTEMPTS):
                try:
                    response = self._client.models.generate_content(
                        model=model, contents=user, config=config
                    )
                    text = (response.text or "").strip()
                    if not text:
                        raise ExternalServiceError("The language model returned an empty response.")
                    if model != self._models[0]:
                        logger.info("Recovered via fallback model '%s'", model)
                    return text
                except ExternalServiceError:
                    raise  # our own (e.g. empty response) — do not retry
                except Exception as exc:  # SDK / network / upstream errors
                    last_exc = exc
                    message = str(exc).lower()
                    retryable = any(sig in message for sig in _RETRYABLE_SIGNALS)
                    if retryable and attempt < _MAX_ATTEMPTS - 1:
                        delay = 2**attempt + random.uniform(0, 0.4)  # 1s, 2s (+ jitter)
                        logger.warning(
                            "Gemini '%s' transient error (attempt %d/%d), retrying in %.1fs: %s",
                            model, attempt + 1, _MAX_ATTEMPTS, delay, str(exc)[:120],
                        )
                        time.sleep(delay)
                        continue
                    logger.warning(
                        "Gemini model '%s' failed (%s); failing over to next model if available.",
                        model, str(exc)[:120],
                    )
                    break  # this model is exhausted → try the next one

        logger.error("All Gemini models failed: %s", last_exc)
        detail = str(last_exc or "").lower()
        if "429" in detail or "resource_exhausted" in detail or "quota" in detail:
            raise ExternalServiceError(
                "Gemini free-tier rate limit reached. Please wait ~a minute and try again, "
                "or enable billing on your Google AI Studio project for higher limits."
            ) from last_exc
        raise ExternalServiceError(
            "The language model is temporarily unavailable (upstream overload). "
            "Please try again in a moment."
        ) from last_exc
