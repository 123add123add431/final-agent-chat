"""Model boundary for normal and streaming DeepSeek chat completions."""

from collections.abc import Iterator
from typing import Any

from openai import OpenAI

from .agent import get_client
from .config import Settings, get_settings


def _messages(message: str, history: list[dict[str, str]]) -> list[dict[str, str]]:
    return [*history, {"role": "user", "content": message}]


def complete(message: str, history: list[dict[str, str]], client: Any | None = None) -> str:
    settings = get_settings()
    if not settings.api_key and client is None:
        return f"已收到：{message}"
    client = client or get_client(settings)
    response = client.chat.completions.create(
        model=settings.model_name,
        messages=_messages(message, history),
    )
    return response.choices[0].message.content or ""


def stream_complete(
    message: str,
    history: list[dict[str, str]],
    client: Any | None = None,
    settings: Settings | None = None,
) -> Iterator[str]:
    """Yield content deltas from the provider's native ``stream=True`` response."""
    settings = settings or get_settings()
    if not settings.api_key and client is None:
        # Keep local development usable without credentials while preserving the
        # same chunked interface used by the real provider.
        yield from f"已收到：{message}"
        return
    client = client or get_client(settings)
    response_stream = client.chat.completions.create(
        model=settings.model_name,
        messages=_messages(message, history),
        stream=True,
    )
    for chunk in response_stream:
        choices = getattr(chunk, "choices", None) or []
        if not choices:
            continue
        delta = getattr(choices[0], "delta", None)
        content = getattr(delta, "content", None) if delta is not None else None
        if content:
            yield content
