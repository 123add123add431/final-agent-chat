from fastapi.testclient import TestClient

from app.config import Settings
from app.main import build_app


def test_health_endpoint(tmp_path):
    client = TestClient(build_app(f"sqlite:///{tmp_path / 'health.db'}"))
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_deepseek_environment_aliases():
    settings = Settings(
        _env_file=None,
        DEEPSEEK_API_KEY="secret",
        DEEPSEEK_MODEL="deepseek-chat-test",
        DEEPSEEK_BASE_URL="https://example.com",
    )
    assert settings.api_key == "secret"
    assert settings.model_name == "deepseek-chat-test"
    assert settings.base_url == "https://example.com"
