from collections.abc import Iterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import llm
from .agent import AgentResult, run_agent
from .config import get_settings
from .database import create_database, create_session_factory
from .schemas import AgentResponse, ChatRequest, ChatResponse, HistoryResponse, MessageResponse, SessionListResponse
from .store import ChatStore


def build_app(database_url: str | None = None, agent_runner=None, stream_runner=None) -> FastAPI:
    settings = get_settings()
    factory = create_session_factory(database_url or settings.database_url)
    store = ChatStore(factory)
    create_database(factory)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield

    app = FastAPI(title="Agent Chat API", version="0.1.0", lifespan=lifespan)
    app.state.store = store
    app.state.agent_runner = agent_runner or run_agent
    app.state.stream_runner = stream_runner or llm.stream_complete

    def get_store(request: Request) -> ChatStore:
        return request.app.state.store

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/chat", response_model=ChatResponse)
    def chat(payload: ChatRequest, store: ChatStore = Depends(get_store)) -> ChatResponse:
        history = store.history_as_dicts(payload.session_id)
        reply = llm.complete(payload.message, history)
        if not reply.strip():
            raise HTTPException(status_code=502, detail="模型返回了空回复")
        store.add_round(payload.session_id, payload.message, reply)
        return ChatResponse(session_id=payload.session_id, reply=reply)

    @app.post("/chat/stream")
    def chat_stream(payload: ChatRequest, store: ChatStore = Depends(get_store)) -> StreamingResponse:
        history = store.history_as_dicts(payload.session_id)

        def chunks() -> Iterator[str]:
            collected: list[str] = []
            try:
                for delta in app.state.stream_runner(payload.message, history):
                    collected.append(delta)
                    yield delta
            except Exception as exc:
                # The response has already started, so report the readable error
                # in-band and deliberately leave the incomplete turn unpersisted.
                yield f"\n[模型调用失败：{type(exc).__name__}]"
                return
            reply = "".join(collected)
            if reply.strip():
                store.add_round(payload.session_id, payload.message, reply)

        return StreamingResponse(chunks(), media_type="text/plain; charset=utf-8")

    @app.post("/agent", response_model=AgentResponse)
    def agent(payload: ChatRequest, store: ChatStore = Depends(get_store)) -> AgentResponse:
        history = store.history_as_dicts(payload.session_id)
        try:
            result: AgentResult = app.state.agent_runner(payload.message, history)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Agent 调用失败：{type(exc).__name__}") from exc
        if not result.reply.strip():
            raise HTTPException(status_code=502, detail="Agent 返回了空回复")
        store.add_round(payload.session_id, payload.message, result.reply)
        return AgentResponse(
            session_id=payload.session_id,
            reply=result.reply,
            steps=result.steps,
            sources=result.sources,
        )

    @app.post("/sessions/{session_id}", status_code=201)
    def create_session(session_id: str, store: ChatStore = Depends(get_store)) -> dict[str, str]:
        if store.session_exists(session_id):
            raise HTTPException(status_code=409, detail="会话已存在")
        store.ensure_session(session_id)
        return {"session_id": session_id}

    @app.get("/sessions", response_model=SessionListResponse)
    def list_sessions(store: ChatStore = Depends(get_store)) -> SessionListResponse:
        return SessionListResponse(sessions=store.list_sessions())

    @app.get("/sessions/{session_id}/messages", response_model=HistoryResponse)
    def get_messages(
        session_id: str,
        keyword: str | None = Query(default=None),
        store: ChatStore = Depends(get_store),
    ) -> HistoryResponse:
        if not store.session_exists(session_id):
            raise HTTPException(status_code=404, detail="会话不存在")
        messages = store.get_messages(session_id, keyword)
        return HistoryResponse(
            session_id=session_id,
            messages=[MessageResponse.model_validate(m, from_attributes=True) for m in messages],
        )

    @app.delete("/sessions/{session_id}", status_code=204)
    def delete_session(session_id: str, store: ChatStore = Depends(get_store)) -> None:
        if not store.delete_session(session_id):
            raise HTTPException(status_code=404, detail="会话不存在")

    # In production, serve the built Vue SPA from the same FastAPI process.
    # The directory is optional so backend-only tests and development remain usable.
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist.is_dir():
        assets = dist / "assets"
        if assets.is_dir():
            app.mount("/assets", StaticFiles(directory=assets), name="frontend-assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def frontend_fallback(full_path: str):
            requested = dist / full_path
            if full_path and requested.is_file():
                return FileResponse(requested)
            return FileResponse(dist / "index.html")

    return app


app = build_app()
