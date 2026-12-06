"""Free-only OpenRouter text client. No network calls at import time."""

import os
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from threading import Lock
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx


ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openrouter/free"
CATALOG = "https://openrouter.ai/api/v1/models"
CATALOG_TTL = 300
FAMILIES = {
    "analytics": ("qwen/", "deepseek/", "openai/", "google/", "nvidia/", "baidu/", "liquid/"),
    "reasoning": ("deepseek/", "qwen/", "openai/", "google/", "nvidia/", "baidu/", "liquid/"),
    "conversation": ("google/", "qwen/", "openai/", "deepseek/", "nvidia/", "baidu/", "liquid/"),
}
_catalog_lock = Lock()
_catalog_cache = (0.0, ())
MAX_ATTEMPTS = 3
MAX_RETRY_DELAY = 5.0
MAX_MESSAGE_CHARS = 24000
MAX_MESSAGES = 24
RETRYABLE = {408, 429, 500, 502, 503, 504}


class OpenRouterError(RuntimeError):
    """Safe error for presentation to callers."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class ChatResult:
    text: str
    model: str


def _retry_delay(value: str | None, attempt: int) -> float:
    if value:
        try:
            delay = float(value)
        except ValueError:
            try:
                timestamp = parsedate_to_datetime(value)
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                delay = (timestamp - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError, OverflowError):
                delay = 2 ** (attempt - 1)
        if delay != delay:
            return float("inf")
        return max(0.0, delay)
    return float(2 ** (attempt - 1))


def _validate_messages(messages: Sequence[Mapping[str, str]]) -> list[dict[str, str]]:
    if not isinstance(messages, (list, tuple)) or not 1 <= len(messages) <= MAX_MESSAGES:
        raise OpenRouterError("invalid_input", "Provide 1 to 24 text messages.")
    validated = []
    for message in messages:
        if not isinstance(message, Mapping) or set(message) != {"role", "content"}:
            raise OpenRouterError("invalid_input", "Messages must contain role and content only.")
        role, content = message["role"], message["content"]
        if role not in ("system", "user", "assistant") or not isinstance(content, str) or not content.strip():
            raise OpenRouterError("invalid_input", "Invalid text message or role.")
        validated.append({"role": role, "content": content})
    if sum(len(item["content"]) for item in validated) > MAX_MESSAGE_CHARS:
        raise OpenRouterError("invalid_input", "Conversation exceeds the text limit.")
    return validated


def _parse_response(response: httpx.Response) -> ChatResult:
    try:
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError
        if data.get("error"):
            raise OpenRouterError("provider_error", "The model returned an error.")
        choice = data["choices"][0]
        content = choice["message"]["content"]
        model = data["model"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError
        if not isinstance(model, str) or not model.strip():
            raise ValueError
        if choice.get("finish_reason") == "error":
            raise OpenRouterError("provider_error", "The model returned an error.")
        return ChatResult(text=content.strip(), model=model)
    except (ValueError, TypeError, KeyError, IndexError, AttributeError):
        raise OpenRouterError("invalid_response", "The model returned an invalid text response.") from None


def _zero_price(value):
    try:
        return Decimal(str(value)).is_finite() and Decimal(str(value)) == 0
    except (InvalidOperation, ValueError, TypeError):
        return False


def eligible_models(data):
    """Require explicit free IDs, zero listed prices and text capability."""
    if not isinstance(data, dict) or not isinstance(data.get("data"), list):
        return ()
    models = []
    for entry in data["data"]:
        if not isinstance(entry, dict):
            continue
        model = entry.get("id")
        pricing = entry.get("pricing")
        arch = entry.get("architecture")
        if not isinstance(model, str) or not model.endswith(":free"):
            continue
        if not isinstance(pricing, dict) or not isinstance(arch, dict):
            continue
        if not {"prompt", "completion"} <= pricing.keys():
            continue
        if not all(_zero_price(value) for value in pricing.values()):
            continue
        inputs, outputs = arch.get("input_modalities"), arch.get("output_modalities")
        if not isinstance(inputs, list) or not isinstance(outputs, list):
            continue
        if "text" not in inputs or "text" not in outputs:
            continue
        models.append(model)
    return tuple(sorted(set(models)))


def select_model(models, task):
    """Family preferences are heuristics, not benchmarked rankings."""
    for family in FAMILIES.get(task, ()):
        candidates = sorted(model for model in models if model.startswith(family))
        if candidates:
            return candidates[0]
    return MODEL


def discover_models(client, *, cache=True):
    global _catalog_cache
    now = time.monotonic()
    with _catalog_lock:
        expires, cached = _catalog_cache
        if cache and now < expires:
            return cached
        try:
            response = client.get(CATALOG, timeout=5.0)
            response.raise_for_status()
            models = eligible_models(response.json())
        except (httpx.HTTPError, ValueError, TypeError):
            models = ()
        if cache:
            _catalog_cache = (time.monotonic() + CATALOG_TTL, models)
        return models


class OpenRouterClient:
    """Synchronous client; invoke off the event loop in async applications."""

    def __init__(self, api_key: str | None = None, *, transport: httpx.BaseTransport | None = None):
        key = api_key if api_key is not None else os.getenv("OPENROUTER_API_KEY", "")
        if not isinstance(key, str) or not key.strip():
            raise OpenRouterError("not_configured", "OpenRouter API key is not configured.")
        key = key.strip()
        if any(ord(char) < 33 or ord(char) > 126 for char in key):
            raise OpenRouterError("not_configured", "OpenRouter API key is invalid.")
        self._api_key = key
        self._transport = transport

    def complete(self, messages: Sequence[Mapping[str, str]], *, max_tokens: int = 1024, task: str | None = None) -> ChatResult:
        validated = _validate_messages(messages)
        if type(max_tokens) is not int or not 1 <= max_tokens <= 2048:
            raise OpenRouterError("invalid_input", "Response token limit must be between 1 and 2048.")
        payload = {
            "model": MODEL,
            "messages": validated,
            "temperature": 0.1,
            "max_tokens": max_tokens,
            "stream": False,
        }
        headers = {"Authorization": f"Bearer {self._api_key}", "X-Title": "RetailGPT"}
        timeout = httpx.Timeout(20.0, connect=5.0, write=10.0, pool=5.0)
        with httpx.Client(timeout=timeout, follow_redirects=False, trust_env=False,
                          transport=self._transport) as client:
            models = ()
            if task in FAMILIES:
                models = discover_models(client, cache=self._transport is None)
                payload["model"] = select_model(models, task)
            attempted_models = set()
            for attempt in range(1, MAX_ATTEMPTS + 1):
                attempted_models.add(payload["model"])
                retry_after = None
                try:
                    response = client.post(ENDPOINT, json=payload, headers=headers)
                except (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError):
                    error = OpenRouterError("unavailable", "OpenRouter is temporarily unavailable.")
                except httpx.HTTPError:
                    raise OpenRouterError("request_failed", "OpenRouter request failed.") from None
                else:
                    status = response.status_code
                    if status == 200:
                        result = _parse_response(response)
                        if self._api_key in result.text or self._api_key in result.model:
                            raise OpenRouterError("invalid_response", "The model returned unsafe content.")
                        return result
                    if status in (401, 403):
                        raise OpenRouterError("authentication", "OpenRouter authentication failed.")
                    if status in (404, 503) and payload["model"] != MODEL and attempt < MAX_ATTEMPTS:
                        # Free model disappeared or its provider is unavailable.
                        payload["model"] = MODEL
                        delay = _retry_delay(response.headers.get("Retry-After"), attempt)
                        if delay > MAX_RETRY_DELAY:
                            raise OpenRouterError("unavailable", "OpenRouter is temporarily unavailable.")
                        time.sleep(delay)
                        continue
                    if status == 402:
                        raise OpenRouterError("quota", "OpenRouter quota or account limit reached.")
                    if status not in RETRYABLE:
                        raise OpenRouterError("request_failed", "OpenRouter rejected the request.")
                    retry_after = response.headers.get("Retry-After")
                    error = OpenRouterError(
                        "rate_limited" if status == 429 else "unavailable",
                        "OpenRouter free-model limit reached." if status == 429
                        else "OpenRouter is temporarily unavailable.",
                    )
                if attempt == MAX_ATTEMPTS:
                    raise error from None
                delay = _retry_delay(retry_after, attempt)
                # Do not retry earlier than instructed or wait indefinitely.
                if delay > MAX_RETRY_DELAY or delay != delay:
                    raise error from None
                if error.code == "rate_limited" and models:
                    remaining = [model for model in models if model not in attempted_models]
                    current_family = payload["model"].partition("/")[0]
                    other_families = [
                        model for model in remaining if model.partition("/")[0] != current_family
                    ]
                    candidates = other_families or remaining
                    if not candidates:
                        raise error from None
                    preferred = select_model(candidates, task)
                    payload["model"] = candidates[0] if preferred == MODEL else preferred
                time.sleep(delay)
        raise OpenRouterError("unavailable", "OpenRouter is temporarily unavailable.")
