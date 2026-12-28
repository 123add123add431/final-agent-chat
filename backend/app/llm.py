"""Model boundary. The real provider will be added after the persistence base is stable."""


def complete(message: str, history: list[dict[str, str]]) -> str:
    """Return a deterministic local reply until a model client is configured."""
    return f"已收到：{message}"
