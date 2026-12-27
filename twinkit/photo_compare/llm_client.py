"""One way to call an LLM, whichever provider is chosen.

Set LLM_PROVIDER to ollama, openrouter, anthropic or cerebras (see the settings
below), then call complete(). The app never needs to know which provider ran.

    from llm_client import complete, LLMError

    result = complete("Summarise this in one sentence: ...")
    print(result.text)

    result = complete("What is in this picture?", images=["photo.jpg"],
                      schema={"type": "object",
                              "properties": {"subject": {"type": "string"}},
                              "required": ["subject"],
                              "additionalProperties": False})
    print(result.data["subject"])

Settings (environment variables):
    LLM_PROVIDER         ollama | openrouter | anthropic | cerebras   (default anthropic)
    OLLAMA_BASE_URL      default http://localhost:11434
    OLLAMA_MODEL         required for ollama
    OPENROUTER_API_KEY   OPENROUTER_MODEL   default anthropic/claude-opus-5.5
    ANTHROPIC_API_KEY    ANTHROPIC_MODEL    default claude-opus-5-5
    CEREBRAS_API_KEY     CEREBRAS_MODEL     default qwen-3.8-27b

Packages, imported only when their provider is used:
    anthropic -> anthropic      openrouter, cerebras -> openai      ollama -> httpx
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence, Union

PROVIDERS = ("ollama", "openrouter", "anthropic", "cerebras")

DEFAULT_MODELS = {
    "openrouter": "anthropic/claude-opus-5.5",
    "anthropic": "claude-opus-5-5",
    "cerebras": "qwen-3.8-27b",
}
OPENAI_STYLE = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "cerebras": ("https://api.cerebras.ai/v1", "CEREBRAS_API_KEY"),
}

Image = Union[bytes, str, Path]


class LLMError(Exception):
    """A failed call. `kind` is one of: bad_key, rate_limited, refused,
    truncated, unreadable, unavailable, http, config."""

    def __init__(self, kind: str, message: str, status: Optional[int] = None):
        super().__init__(f"{kind}: {message}")
        self.kind = kind
        self.message = message
        self.status = status


@dataclass
class LLMResult:
    text: str
    #: The parsed JSON when a schema was given, otherwise None.
    data: Any
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    #: What the provider said the call cost. None when it does not say.
    cost_usd: Optional[float] = None


def current_provider() -> str:
    provider = os.getenv("LLM_PROVIDER", "anthropic").strip().lower()
    if provider not in PROVIDERS:
        raise LLMError("config", f"LLM_PROVIDER is '{provider}'; use one of {', '.join(PROVIDERS)}")
    return provider


def current_model(provider: Optional[str] = None) -> str:
    provider = provider or current_provider()
    model = os.getenv(f"{provider.upper()}_MODEL", "").strip() or DEFAULT_MODELS.get(provider, "")
    if not model:
        raise LLMError("config", "Set OLLAMA_MODEL to a model you have pulled, for example with 'ollama pull'")
    return model


def check() -> str:
    """Raise LLMError if the chosen provider cannot be used. Call at startup."""
    provider = current_provider()
    model = current_model(provider)
    if provider == "ollama":
        import httpx

        base = _ollama_base()
        try:
            listed = httpx.get(f"{base}/v1/models", timeout=5).json()
        except Exception as error:  # noqa: BLE001 - any failure means "not reachable"
            raise LLMError("unavailable", f"Ollama did not answer at {base} ({error}). Check OLLAMA_BASE_URL.")
        names = [entry.get("id", "") for entry in listed.get("data", [])]
        if model not in names and f"{model}:latest" not in names:
            raise LLMError("config", f"Ollama has no model '{model}'. Installed: {', '.join(names) or 'none'}")
    else:
        _key(provider)
    return f"{provider} / {model}"


def complete(
    prompt: str,
    *,
    system: Optional[str] = None,
    images: Optional[Sequence[Image]] = None,
    schema: Optional[dict] = None,
    schema_name: str = "answer",
    max_tokens: int = 4096,
    provider: Optional[str] = None,
    model: Optional[str] = None,
) -> LLMResult:
    """Send one prompt and return the answer.

    images: file paths or raw bytes (JPEG or PNG).
    schema: a JSON schema the answer must match; the parsed answer is in `.data`.
            Keep it portable: every object lists all its properties as required
            and sets additionalProperties to False.
    """
    provider = (provider or current_provider()).lower()
    if provider not in PROVIDERS:
        raise LLMError("config", f"Unknown provider '{provider}'")
    model = model or current_model(provider)
    pictures = [_load(image) for image in images or []]

    if provider == "anthropic":
        text, tokens_in, tokens_out, cost = _anthropic(prompt, system, pictures, schema, max_tokens, model)
    elif provider == "ollama":
        text, tokens_in, tokens_out, cost = _ollama(prompt, system, pictures, schema, max_tokens, model)
    else:
        text, tokens_in, tokens_out, cost = _openai_style(
            provider, prompt, system, pictures, schema, schema_name, max_tokens, model)

    data = None
    if schema is not None:
        try:
            data = json.loads(_unfenced(text))
        except json.JSONDecodeError:
            raise LLMError("unreadable", f"The answer is not JSON: {text[:200]}")
    return LLMResult(text, data, provider, model, tokens_in, tokens_out, cost)


# --- Anthropic -------------------------------------------------------------


def _anthropic(prompt, system, pictures, schema, max_tokens, model):
    import anthropic

    content: list[dict] = [
        {"type": "image", "source": {"type": "base64", "media_type": media, "data": _b64(raw)}}
        for raw, media in pictures
    ]
    content.append({"type": "text", "text": prompt})
    request: dict[str, Any] = {
        "model": model,
        "max_tokens": max_tokens,
        "messages": [{"role": "user", "content": content}],
    }
    if system:
        request["system"] = system
    if schema is not None:
        request["output_config"] = {"format": {"type": "json_schema", "schema": schema}}

    client = anthropic.Anthropic(api_key=_key("anthropic"))
    try:
        reply = client.messages.create(**request)
    except anthropic.AuthenticationError as error:
        raise LLMError("bad_key", str(error), 401)
    except anthropic.RateLimitError as error:
        raise LLMError("rate_limited", str(error), 429)
    except anthropic.APIStatusError as error:
        kind = "rate_limited" if error.status_code == 529 else "http"
        raise LLMError(kind, str(error), error.status_code)
    except anthropic.APIConnectionError as error:
        raise LLMError("unavailable", str(error))

    # A refusal is a normal reply whose content must not be read.
    if reply.stop_reason == "refusal":
        raise LLMError("refused", "The model declined this request")
    if reply.stop_reason == "max_tokens":
        raise LLMError("truncated", "The answer was cut off; raise max_tokens")
    texts = [block.text for block in reply.content if block.type == "text"]
    if not texts:
        raise LLMError("unreadable", "The reply has no text")
    return texts[-1], reply.usage.input_tokens, reply.usage.output_tokens, None


# --- OpenRouter and Cerebras (OpenAI chat-completions format) ---------------


def _openai_style(provider, prompt, system, pictures, schema, schema_name, max_tokens, model):
    import openai

    base_url, _ = OPENAI_STYLE[provider]
    content: list[dict] = [
        {"type": "image_url", "image_url": {"url": f"data:{media};base64,{_b64(raw)}"}}
        for raw, media in pictures
    ]
    content.append({"type": "text", "text": prompt})
    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": content if pictures else prompt})

    request: dict[str, Any] = {"model": model, "messages": messages, "max_tokens": max_tokens}
    extra: dict[str, Any] = {}
    if schema is not None:
        request["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        }
        if provider == "openrouter":
            # Route only to a provider that enforces the schema; otherwise a
            # model may answer in free text without any error.
            extra["provider"] = {"require_parameters": True}

    client = openai.OpenAI(api_key=_key(provider), base_url=base_url)
    try:
        reply = client.chat.completions.create(**request, extra_body=extra or None)
    except openai.AuthenticationError as error:
        raise LLMError("bad_key", str(error), 401)
    except openai.RateLimitError as error:
        raise LLMError("rate_limited", str(error), 429)
    except openai.APIStatusError as error:
        raise LLMError("http", str(error), error.status_code)
    except openai.APIConnectionError as error:
        raise LLMError("unavailable", str(error))

    # OpenRouter can report a failure inside a 200 reply.
    failure = (getattr(reply, "model_extra", None) or {}).get("error")
    if failure:
        raise LLMError("http", str(failure.get("message", failure)), failure.get("code"))
    if not reply.choices:
        raise LLMError("unreadable", "The reply has no choices")
    choice = reply.choices[0]
    if choice.finish_reason == "content_filter" or getattr(choice.message, "refusal", None):
        raise LLMError("refused", "The model declined this request")
    if choice.finish_reason == "length":
        raise LLMError("truncated", "The answer was cut off; raise max_tokens")
    text = choice.message.content or ""
    if not text:
        raise LLMError("unreadable", "The reply has no text")

    usage = reply.usage
    cost = (getattr(usage, "model_extra", None) or {}).get("cost") if usage else None
    return (
        text,
        getattr(usage, "prompt_tokens", 0) or 0,
        getattr(usage, "completion_tokens", 0) or 0,
        float(cost) if cost is not None else None,
    )


# --- Ollama (native API) ---------------------------------------------------


def _ollama_base() -> str:
    return os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")


def _ollama(prompt, system, pictures, schema, max_tokens, model):
    import httpx

    message: dict[str, Any] = {"role": "user", "content": prompt}
    if pictures:
        message["images"] = [_b64(raw) for raw, _ in pictures]
    messages: list[dict] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append(message)

    body: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"num_predict": max_tokens},
    }
    if schema is not None:
        body["format"] = schema

    base = _ollama_base()
    try:
        response = httpx.post(f"{base}/api/chat", json=body, timeout=600)
    except httpx.HTTPError as error:
        raise LLMError("unavailable", f"Ollama did not answer at {base} ({error}). Check OLLAMA_BASE_URL.")
    if response.status_code != 200:
        kind = "rate_limited" if response.status_code == 503 else "http"
        raise LLMError(kind, response.text[:300], response.status_code)
    reply = response.json()
    if reply.get("done_reason") == "length":
        raise LLMError("truncated", "The answer was cut off; raise max_tokens")
    text = (reply.get("message") or {}).get("content", "")
    if not text:
        raise LLMError("unreadable", "The reply has no text")
    # A local model costs nothing per call.
    return text, reply.get("prompt_eval_count", 0), reply.get("eval_count", 0), 0.0


# --- Helpers ---------------------------------------------------------------


def _key(provider: str) -> str:
    name = f"{provider.upper()}_API_KEY"
    key = os.getenv(name, "").strip()
    if not key:
        raise LLMError("bad_key", f"{name} is not set")
    return key


def _load(image: Image) -> tuple[bytes, str]:
    """Return the image bytes and media type."""
    if isinstance(image, (bytes, bytearray)):
        raw = bytes(image)
        media = "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        return raw, media
    path = Path(image)
    media = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    return path.read_bytes(), media


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unfenced(text: str) -> str:
    """Some models wrap JSON in a Markdown code fence even when given a schema."""
    stripped = text.strip()
    if stripped.startswith("```") and stripped.endswith("```") and "\n" in stripped:
        return stripped[stripped.index("\n") + 1 : -3].strip()
    return stripped


if __name__ == "__main__":
    print("Using", check())
    print(complete("Reply with the single word: ready").text)
