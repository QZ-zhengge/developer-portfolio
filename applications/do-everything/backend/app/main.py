"""FastAPI 应用入口。

后端不直接转发 AI 请求（避免用户 API key 经过我们服务器明文流转），
仅负责：账号体系、AI 配置加密存储、云盘文件管理。
对话请求由前端直接通过 HTTPS 发往用户配置的 base_url，API key 仅在
用户主动请求时由后端解密返回给已认证用户本人。
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .routers import ai_config, auth, files


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="AI Chat Backend",
    version="1.0.0",
    description="Flutter AI 对话工具后端：账号、配置加密、云盘",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(ai_config.router)
app.include_router(files.router)


@app.get("/", tags=["meta"])
def root() -> dict:
    return {"name": "AI Chat Backend", "version": "1.0.0", "ok": True}


@app.get("/health", tags=["meta"])
def health() -> dict:
    return {"ok": True}
