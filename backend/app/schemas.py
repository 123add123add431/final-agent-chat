from datetime import datetime

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=20_000)


class MessageResponse(BaseModel):
    role: str
    content: str
    created_at: datetime


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class AgentStep(BaseModel):
    type: str
    query: str
    count: int


class Source(BaseModel):
    title: str
    url: str


class AgentResponse(ChatResponse):
    steps: list[AgentStep]
    sources: list[Source]


class SessionListResponse(BaseModel):
    sessions: list[str]


class HistoryResponse(BaseModel):
    session_id: str
    messages: list[MessageResponse]
