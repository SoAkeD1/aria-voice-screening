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


def is_daily_quota(exc: Exception) -> bool:
    text = str(exc)
    return "429" in text and ("PerDay" in text or "per day" in text.lower())


class KeyedClient:
    """A google-genai client that moves to the next API key when the current key's daily quota
    is used up. Keys are never logged; only their position ("key 2 of 2") is."""

    def __init__(self, api_keys: list[str], timeout_ms: int):
        from google import genai
        from google.genai import types

        if not api_keys:
            raise LLMError("GEMINI_API_KEY is empty in .env")
        self._clients = [
            genai.Client(api_key=k, http_options=types.HttpOptions(timeout=timeout_ms))
            for k in api_keys
        ]
        self.index = 0

    def generate_content(self, **kwargs):
        while True:
            try:
                return self._clients[self.index].models.generate_content(**kwargs)
            except Exception as exc:
                if is_daily_quota(exc) and self.index + 1 < len(self._clients):
                    self.index += 1
                    log.warning(
                        "daily quota used up; switching to key %d of %d",
                        self.index + 1,
                        len(self._clients),
                    )
                    continue
                raise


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
    # One request. Scoring a whole rubric can take a thinking model over a minute; without a
    # limit a stalled call would block the worker forever.
    TIMEOUT_MS = 180_000

    def __init__(self, api_keys: str | list[str], *, live: bool = False):
        # Live (during a call): the candidate is waiting, so one quick retry and a short timeout;
        # the interview has a safe fallback. Background jobs can afford to wait and retry.
        self.live = live
        if live:
            self.MAX_TRIES, self.TIMEOUT_MS, self.RATE_LIMIT_WAIT_S = 2, 10_000, 1
        keys = [api_keys] if isinstance(api_keys, str) else api_keys
        self._client = KeyedClient(keys, self.TIMEOUT_MS)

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
                reply = self._client.generate_content(model=model, contents=prompt, config=config)
                return schema.model_validate_json(reply.text)
            except ValidationError as exc:  # answered, but not in the shape we asked for
                last_error = exc
                log.warning("LLM reply did not match %s (try %d)", schema.__name__, attempt)
            except Exception as exc:  # network, quota, server errors
                last_error = exc
                kind = classify_error(exc)
                if kind == "fatal" or attempt == self.MAX_TRIES:
                    break  # e.g. daily quota used up or a bad key: waiting will not help
                if self.live:
                    wait = 1
                elif kind == "rate_limit":
                    wait = self.RATE_LIMIT_WAIT_S
                else:
                    wait = 5 * 2 ** (attempt - 1)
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


def get_llm(*, live: bool = False) -> LLM:
    """`live=True` for calls made while a candidate is waiting (short timeout, one retry)."""
    settings = get_settings()
    if settings.llm_provider == "gemini":
        if not settings.gemini_api_key:
            raise LLMError("GEMINI_API_KEY is empty in .env")
        return GeminiLLM(settings.gemini_api_keys, live=live)
    raise LLMError(f"unknown LLM_PROVIDER: {settings.llm_provider}")
