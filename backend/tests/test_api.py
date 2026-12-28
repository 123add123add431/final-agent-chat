from fastapi.testclient import TestClient

from app.main import build_app


def make_client(tmp_path):
    return TestClient(build_app(f"sqlite:///{tmp_path / 'test.db'}"))


def test_chat_persists_history_and_isolates_sessions(tmp_path):
    client = make_client(tmp_path)
    response = client.post("/chat", json={"session_id": "a", "message": "你好"})
    assert response.status_code == 200
    assert response.json()["reply"] == "已收到：你好"

    history = client.get("/sessions/a/messages")
    assert [item["role"] for item in history.json()["messages"]] == ["user", "assistant"]
    assert client.get("/sessions/missing/messages").status_code == 404


def test_keyword_query_and_delete(tmp_path):
    client = make_client(tmp_path)
    client.post("/chat", json={"session_id": "a", "message": "苹果"})
    client.post("/chat", json={"session_id": "a", "message": "香蕉"})
    result = client.get("/sessions/a/messages?keyword=苹果")
    assert len(result.json()["messages"]) == 2
    assert result.json()["messages"][0]["content"] == "苹果"
    assert client.delete("/sessions/a").status_code == 204
    assert client.get("/sessions/a/messages").status_code == 404
