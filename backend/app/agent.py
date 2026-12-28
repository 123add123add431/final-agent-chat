"""Tool-calling Agent implementation for the DeepSeek-compatible API."""

from dataclasses import dataclass, field
import json
import os
from collections.abc import Callable
from typing import Any

import httpx
from openai import OpenAI

from .config import Settings, get_settings

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_web",
            "description": "搜索互联网，适用于最新信息、事实核查和用户明确要求联网搜索的情况。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "minimum": 1, "maximum": 5},
                },
                "required": ["query"],
            },
        },
    }
]


@dataclass
class AgentResult:
    reply: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)


def get_client(settings: Settings | None = None) -> OpenAI:
    settings = settings or get_settings()
    if not settings.api_key:
        raise RuntimeError("未配置 API_KEY")
    return OpenAI(api_key=settings.api_key, base_url=settings.base_url)


def search_web(query: str, count: int = 3, settings: Settings | None = None) -> list[dict[str, str]]:
    """Call DeepSeek search and return a bounded, model-friendly result list."""
    settings = settings or get_settings()
    if not settings.api_key:
        return [{"error": "未配置 API_KEY，无法搜索"}]
    try:
        response = httpx.post(
            f"{settings.base_url.rstrip('/')}/v1/tools/search",
            headers={"Authorization": f"Bearer {settings.api_key}"},
            json={"query": query, "count": max(1, min(count, 5)), "need_content": False},
            timeout=30,
        )
        response.raise_for_status()
        items = response.json().get("results", [])
        return [
            {
                "title": str(item.get("title", "")),
                "url": str(item.get("url", "")),
                "summary": str(item.get("summary", ""))[:500],
            }
            for item in items
        ]
    except Exception as exc:
        return [{"error": f"搜索失败：{type(exc).__name__}"}]


def _message_dict(message: Any) -> dict[str, Any]:
    if isinstance(message, dict):
        return message
    if hasattr(message, "model_dump"):
        return message.model_dump(exclude_none=True)
    result = {"role": getattr(message, "role", "assistant"), "content": getattr(message, "content", None)}
    tool_calls = getattr(message, "tool_calls", None)
    if tool_calls:
        result["tool_calls"] = [_message_dict(call) for call in tool_calls]
    return {key: value for key, value in result.items() if value is not None}


def run_agent(
    question: str,
    history: list[dict[str, str]] | None = None,
    *,
    client: Any | None = None,
    search: Callable[..., list[dict[str, str]]] = search_web,
    max_steps: int = 5,
    settings: Settings | None = None,
) -> AgentResult:
    settings = settings or get_settings()
    client = client or get_client(settings)
    messages: list[dict[str, Any]] = list(history or [])
    messages.append({"role": "user", "content": question})
    steps: list[dict[str, Any]] = []
    sources_by_url: dict[str, dict[str, str]] = {}

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=settings.model_name,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        message = response.choices[0].message
        message_dict = _message_dict(message)
        messages.append(message_dict)
        tool_calls = getattr(message, "tool_calls", None) or message_dict.get("tool_calls", [])
        if not tool_calls:
            return AgentResult(str(getattr(message, "content", None) or message_dict.get("content") or ""), steps, list(sources_by_url.values()))

        for call in tool_calls:
            call_dict = _message_dict(call)
            function = getattr(call, "function", None)
            function_dict = _message_dict(function) if function is not None else call_dict.get("function", {})
            name = getattr(function, "name", None) or function_dict.get("name", "")
            raw_arguments = getattr(function, "arguments", None) or function_dict.get("arguments", "{}")
            try:
                arguments = json.loads(raw_arguments or "{}")
            except (TypeError, json.JSONDecodeError):
                arguments = {}
            call_id = getattr(call, "id", None) or call_dict.get("id", "call_unknown")

            if name == "search_web":
                query = str(arguments.get("query", ""))
                try:
                    results = search(query=query, count=int(arguments.get("count", 3)))
                except Exception as exc:
                    results = [{"error": f"搜索失败：{type(exc).__name__}"}]
                valid_results = [item for item in results if item.get("url")]
                steps.append({"type": "search", "query": query, "count": len(valid_results)})
                for item in valid_results:
                    sources_by_url[item["url"]] = {"title": item.get("title", ""), "url": item["url"]}
                tool_content = json.dumps(results, ensure_ascii=False)
            else:
                tool_content = json.dumps({"error": f"未知工具：{name}"}, ensure_ascii=False)
            messages.append({"role": "tool", "tool_call_id": call_id, "content": tool_content})

    messages.append({"role": "user", "content": "请基于已有结果直接回答，不要再调用工具。"})
    final = client.chat.completions.create(model=settings.model_name, messages=messages)
    final_message = final.choices[0].message
    final_dict = _message_dict(final_message)
    return AgentResult(str(getattr(final_message, "content", None) or final_dict.get("content") or ""), steps, list(sources_by_url.values()))
