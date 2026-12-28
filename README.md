# 全栈 Agent 聊天应用

基于 Vue 3、FastAPI、SQLite、SQLAlchemy ORM 和 DeepSeek 的全栈 Agent 聊天应用。

## 目录

- `backend/` FastAPI 后端、数据库、模型和测试
- `frontend/` Vue 3 前端
- `docs/` 软件设计说明书和项目图示

## 当前状态

项目从零搭建，不复用旧仓库代码。目前已经完成 FastAPI、SQLite、SQLAlchemy ORM、DeepSeek Agent 接口，以及 Vue Router、Pinia 和基础聊天页面。

## 启动后端

```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

## 启动前端

```bash
cd frontend
npm install
npm run dev
```

开发环境下 Vite 会把 `/api` 请求代理到 `http://127.0.0.1:8000`。

## 测试和构建

```bash
cd backend && pytest -q
cd frontend && npm run build
```
