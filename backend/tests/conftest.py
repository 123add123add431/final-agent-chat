import pytest


@pytest.fixture(autouse=True)
def mock_normal_completion(monkeypatch):
    """Keep API tests offline even when a developer has a local .env key."""
    monkeypatch.setattr(
        "app.main.llm.complete",
        lambda message, _history: f"已收到：{message}",
    )
