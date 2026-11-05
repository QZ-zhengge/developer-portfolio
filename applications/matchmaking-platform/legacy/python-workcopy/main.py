"""
main.py - 动融配对平台统一入口

架构：
  - /            → web_app（网站首页）
  - /user         → user_app（用户端页面 + API）
  - /admin        → admin_app（管理端页面 + API）
  - /agreement    → web_app（用户协议页面）
  - /uploads/*    → 静态文件服务（用户上传文件）

所有 App 的数据库连接池在启动时统一初始化。
"""
from __future__ import annotations

import os
import sys
from mimetypes import guess_type
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware

from core import init_pool, close_pool, CORS_ORIGINS, PROJECT_ROOT
from apps.web_app import router as web_router
from apps.user_app import router as user_router
from apps.admin_app import router as admin_router


# ── 静态文件路径（兼容 PyInstaller 冻结） ─────────────────────────────────────
def _base():
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    return PROJECT_ROOT


def _frontend_dir():
    return os.path.join(_base(), "frontend")


def _uploads_dir():
    path = os.path.join(_base(), "uploads")
    os.makedirs(path, exist_ok=True)
    return path


# ── 应用生命周期 ─────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动时初始化数据库连接池，关闭时释放"""
    await init_pool()
    print("[app] 数据库连接池初始化完成")
    yield
    await close_pool()
    print("[app] 数据库连接池已关闭")


# ── 创建 FastAPI 应用 ─────────────────────────────────────────────────────────
app = FastAPI(
    title="动融配对平台",
    description="智能匹配服务系统",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS if CORS_ORIGINS != ["*"] else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── 注册路由 ──────────────────────────────────────────────────────────────────
app.include_router(web_router)
app.include_router(user_router)
app.include_router(admin_router)


# ── 静态文件服务 ──────────────────────────────────────────────────────────────
@app.get("/static/{path}", response_class=Response)
def serve_static(path: str):
    """前端静态资源 /static/* → frontend/*"""
    safe = path.replace("\\", "/")
    # 用户端静态资源
    user_path = os.path.join(_frontend_dir(), "user_app", safe)
    if os.path.isfile(user_path):
        with open(user_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    # 管理端静态资源
    admin_path = os.path.join(_frontend_dir(), "admin_app", safe)
    if os.path.isfile(admin_path):
        with open(admin_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    # 公共静态资源
    public_path = os.path.join(_frontend_dir(), "public", safe)
    if os.path.isfile(public_path):
        with open(public_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    return Response(content="Not Found", status_code=404)


@app.get("/uploads/{path}", response_class=Response)
def serve_upload(path: str):
    """用户上传文件 /uploads/*"""
    safe = path.replace("\\", "/")
    upload_path = os.path.join(_uploads_dir(), safe)
    if os.path.isfile(upload_path):
        with open(upload_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")
    return Response(content="Not Found", status_code=404)


# ── 入口 ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8080,
        reload=False,
        log_level="info",
    )
