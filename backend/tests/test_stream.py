from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.main import build_app


def test_stream_forwards_native_deltas_and_persists_after_completion(tmp_path):
    seen = {}

    def fake_stream(message, history):
        seen["message"] = message
        seen["history"] = history
        yield "第一段"
        yield "第二段"

    client = TestClient(build_app(f"sqlite:///{tmp_path / 'stream.db'}", stream_runner=fake_stream))
    response = client.post("/chat/stream", json={"session_id": "s1", "message": "你好"})
    assert response.status_code == 200
    assert response.text == "第一段第二段"
    assert seen == {"message": "你好", "history": []}

    history = client.get("/sessions/s1/messages").json()["messages"]
    assert [item["content"] for item in history] == ["你好", "第一段第二段"]


def test_stream_error_does_not_persist_incomplete_turn(tmp_path):
    def failing_stream(_message, _history):
        yield "已收到一部分"
        raise TimeoutError("upstream timeout")

    client = TestClient(build_app(f"sqlite:///{tmp_path / 'stream-error.db'}", stream_runner=failing_stream))
    response = client.post("/chat/stream", json={"session_id": "s1", "message": "你好"})
    assert response.status_code == 200
    assert "模型调用失败：TimeoutError" in response.text
    assert client.get("/sessions/s1/messages").status_code == 404


def test_stream_complete_passes_stream_true():
    from app.llm import stream_complete
    from app.config import Settings

    chunks = [
        SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="A"))]),
        SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="B"))]),
    ]
    calls = {}

    class Completions:
        def create(self, **kwargs):
            calls.update(kwargs)
            return iter(chunks)

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=Completions()))
    result = list(stream_complete("问题", [], client=fake_client, settings=Settings(api_key="test")))
    assert result == ["A", "B"]
    assert calls["stream"] is True
