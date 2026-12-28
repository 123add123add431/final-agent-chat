from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.agent import AgentResult, run_agent
from app.main import build_app


def response(message):
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def test_agent_tool_loop_calls_search_and_returns_sources():
    tool_call = SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(name="search_web", arguments='{"query":"DeepSeek 新模型","count":2}'),
    )
    first = SimpleNamespace(role="assistant", content=None, tool_calls=[tool_call])
    second = SimpleNamespace(role="assistant", content="根据搜索结果，DeepSeek 发布了新模型。", tool_calls=None)

    class FakeCompletions:
        def __init__(self):
            self.calls = 0

        def create(self, **_kwargs):
            self.calls += 1
            return response(first if self.calls == 1 else second)

    client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))
    seen = []

    def fake_search(query, count=3):
        seen.append((query, count))
        return [{"title": "官方消息", "url": "https://example.com", "summary": "摘要"}]

    result = run_agent("有什么新模型？", [], client=client, search=fake_search)
    assert result.reply.startswith("根据搜索结果")
    assert seen == [("DeepSeek 新模型", 2)]
    assert result.steps == [{"type": "search", "query": "DeepSeek 新模型", "count": 1}]
    assert result.sources == [{"title": "官方消息", "url": "https://example.com"}]


def test_agent_search_failure_degrades_without_partial_history(tmp_path):
    tool_call = SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(name="search_web", arguments='{"query":"最新消息"}'),
    )
    first = SimpleNamespace(role="assistant", content=None, tool_calls=[tool_call])
    second = SimpleNamespace(role="assistant", content="搜索失败，暂时无法确认最新信息。", tool_calls=None)

    class FakeCompletions:
        def __init__(self):
            self.calls = 0

        def create(self, **_kwargs):
            self.calls += 1
            return response(first if self.calls == 1 else second)

    fake_client = SimpleNamespace(chat=SimpleNamespace(completions=FakeCompletions()))

    def failing_runner(question, history):
        def failing_search(**_kwargs):
            raise TimeoutError("search timeout")

        return run_agent(question, history, client=fake_client, search=failing_search)

    client = TestClient(build_app(f"sqlite:///{tmp_path / 'agent.db'}", agent_runner=failing_runner))
    result = client.post("/agent", json={"session_id": "u1", "message": "查一下最新消息"})
    assert result.status_code == 200
    assert result.json()["reply"].startswith("搜索失败")
    history = client.get("/sessions/u1/messages").json()["messages"]
    assert [item["role"] for item in history] == ["user", "assistant"]
