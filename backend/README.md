# 后端

当前后端提供 FastAPI、SQLite 和 SQLAlchemy ORM 基础能力。

## 启动

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

首次启动会自动创建 `chat.db`。数据库地址可以通过 `DATABASE_URL` 配置。

## 测试

```bash
cd backend
pytest -q
```

测试使用临时 SQLite 数据库，不需要真实模型密钥。

## 当前接口

- `POST /chat` 普通聊天
- `POST /chat/stream` 文本分块输出
- `POST /sessions/{session_id}` 创建会话
- `GET /sessions` 查询会话列表
- `GET /sessions/{session_id}/messages?keyword=...` 查询历史和关键词过滤
- `DELETE /sessions/{session_id}` 删除会话及其消息
- `GET /health` 健康检查
- `POST /agent` 工具调用 Agent，返回搜索步骤和来源

构建前端后，FastAPI 会自动托管 `../frontend/dist`，访问 `http://127.0.0.1:8000` 即可打开完整应用。开发时仍建议分别启动 Vite 和 FastAPI。`/chat/stream` 使用 DeepSeek 原生 `stream=True`，模型分片到达后立即转发给浏览器。

普通聊天目前使用本地确定性回复。`/agent` 使用 DeepSeek 的 OpenAI 兼容接口和 `/v1/tools/search` 搜索接口。请复制 `.env.example` 为 `.env` 并填写 `API_KEY` 或 `DEEPSEEK_API_KEY` 后再使用真实 Agent。
