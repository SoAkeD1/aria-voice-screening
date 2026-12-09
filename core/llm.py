"""Text-LLM interface. The rest of the code asks for "JSON matching this schema" and never
imports a provider SDK directly, so the provider is a config change (LLM_PROVIDER).

`FakeLLM` returns scripted answers, so most tests cost nothing and run offline.
"""

import json
import logging
import time
from collections.abc import Callable
from typing import Protocol, TypeVar

from pydantic import BaseModel, ValidationError

from core.config import get_settings

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMError(RuntimeError):
    pass


class LLM(Protocol):
    def generate_json(
        self, *, system: str, prompt: str, schema: type[T], model: str, temperature: float = 0.2
    ) -> T: ...


def classify_error(exc: Exception) -> str:
    """'rate_limit' (wait and retry), 'transient' (back off and retry) or 'fatal' (give up)."""
    text = str(exc)
    if "429" in text or "RESOURCE_EXHAUSTED" in text:
        # A per-day quota will not come back in seconds; per-minute limits will.
        return "fatal" if "PerDay" in text or "per day" in text.lower() else "rate_limit"
    if any(code in text for code in ("500", "502", "503", "504", "UNAVAILABLE", "INTERNAL")):
        return "transient"
    if isinstance(exc, (TimeoutError, ConnectionError)) or "timed out" in text.lower():
        return "transient"
    return "fatal"


class GeminiLLM:
    """Google Gemini with schema-constrained JSON output."""

    RATE_LIMIT_WAIT_S = 20
    MAX_TRIES = 4
    TIMEOUT_MS = 60_000  # one request; without this a stalled call blocks the worker forever

    def __init__(self, api_key: str):
        from google import genai
        from google.genai import types

        self._client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=self.TIMEOUT_MS)
        )

    def generate_json(self, *, system, prompt, schema, model, temperature=0.2):
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=schema,
            # We never give the model tools, so turn off the SDK's tool-calling loop.
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        last_error: Exception | None = None
        for attempt in range(1, self.MAX_TRIES + 1):
            try:
                reply = self._client.models.generate_content(
                    model=model, contents=prompt, config=config
                )
                return schema.model_validate_json(reply.text)
            except ValidationError as exc:  # answered, but not in the shape we asked for
                last_error = exc
                log.warning("LLM reply did not match %s (try %d)", schema.__name__, attempt)
            except Exception as exc:  # network, quota, server errors
                last_error = exc
                kind = classify_error(exc)
                if kind == "fatal" or attempt == self.MAX_TRIES:
                    break  # e.g. daily quota used up or a bad key: waiting will not help
                wait = self.RATE_LIMIT_WAIT_S if kind == "rate_limit" else 5 * 2 ** (attempt - 1)
                log.warning("LLM %s (try %d); waiting %ss: %s", kind, attempt, wait, str(exc)[:120])
                time.sleep(wait)
        raise LLMError(
            f"{model} failed after retries: {type(last_error).__name__}: {str(last_error)[:200]}"
        )


class FakeLLM:
    """For tests. `responder(schema, system, prompt)` returns a dict for the requested schema."""

    def __init__(self, responder: Callable[[type[BaseModel], str, str], dict]):
        self.responder = responder
        self.calls: list[dict] = []

    def generate_json(self, *, system, prompt, schema, model, temperature=0.2):
        self.calls.append({"schema": schema.__name__, "system": system, "prompt": prompt})
        return schema.model_validate(json.loads(json.dumps(self.responder(schema, system, prompt))))


def get_llm() -> LLM:
    settings = get_settings()
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key:
            raise LLMError("GEMINI_API_KEY is empty in .env")
        return GeminiLLM(settings.gemini_api_key)
    raise LLMError(f"unknown LLM_PROVIDER: {settings.llm_provider}")
