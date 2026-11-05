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
import asyncio
import logging
from mimetypes import guess_type
from contextlib import asynccontextmanager

import pymysql
import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core import init_pool, close_pool, CORS_ORIGINS, PROJECT_ROOT
from apps.web_app import router as web_router
from apps.user_app import router as user_router
from apps.admin_app import router as admin_router

logger = logging.getLogger("uvicorn.error")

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

# 根据环境选择安全配置
_is_dev = os.getenv("ENV", "production") == "development"

if _is_dev:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # 生产环境：allow_credentials=True 时不能使用 ["*"]
    _origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_origins if _origins else ["http://localhost", "https://dongrong.xyz"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

# ── MySQL 断线全局处理器 ─────────────────────────────────────────────────────
_reconnect_lock = asyncio.Lock()


async def _try_reconnect():
    """尝试重建数据库连接池（加锁防止并发重建）"""
    async with _reconnect_lock:
        try:
            logger.warning("[db] 检测到 MySQL 连接异常，尝试重建连接池...")
            await close_pool()
            await init_pool()
            logger.warning("[db] 连接池重建成功")
        except Exception as e:
            logger.error(f"[db] 连接池重建失败: {e}")


@app.exception_handler(pymysql.err.OperationalError)
async def mysql_operational_error_handler(request: Request, exc: pymysql.err.OperationalError):
    """捕获 MySQL 运行时断线（WinError 64 / Lost connection），自动触发重连"""
    logger.error(f"[db] MySQL OperationalError on {request.url.path}: {exc}")
    # 非阻塞触发重连（不等待，让当前请求先返回 503）
    asyncio.create_task(_try_reconnect())
    return JSONResponse(
        status_code=503,
        content={"detail": "数据库连接暂时中断，已自动恢复，请稍后重试"},
    )


try:
    import aiomysql

    @app.exception_handler(aiomysql.OperationalError)
    async def aiomysql_operational_error_handler(request: Request, exc: aiomysql.OperationalError):
        """捕获 aiomysql 异步断线异常，自动触发重连"""
        logger.error(f"[db] aiomysql OperationalError on {request.url.path}: {exc}")
        asyncio.create_task(_try_reconnect())
        return JSONResponse(
            status_code=503,
            content={"detail": "数据库连接暂时中断，已自动恢复，请稍后重试"},
        )
except ImportError:
    pass


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局未捕获异常处理器（记录日志，返回通用错误信息）"""
    logger.error(f"[Unhandled] {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )

# ── 注册路由 ──────────────────────────────────────────────────────────────────
app.include_router(web_router)
app.include_router(user_router)
app.include_router(admin_router)


# ── 静态文件服务 ──────────────────────────────────────────────────────────────

def _is_safe_path(base_dir: str, target_path: str) -> bool:
    """验证目标路径是否在基准目录之内（防路径遍历攻击）"""
    abs_base = os.path.realpath(base_dir)
    abs_target = os.path.realpath(target_path)
    # Windows 不区分大小写
    return os.path.commonpath([abs_base, abs_target]) == abs_base


@app.get("/static/{path:path}", response_class=Response)
def serve_static(path: str):
    """前端静态资源 /static/* → frontend/*"""
    safe = path.replace("\\", "/").lstrip("/")
    # 防止路径遍历攻击
    if ".." in safe:
        return Response(content="Forbidden", status_code=403)

    # 用户端静态资源
    user_path = os.path.join(_frontend_dir(), "user_app", safe)
    if os.path.isfile(user_path) and _is_safe_path(os.path.join(_frontend_dir(), "user_app"), user_path):
        with open(user_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    # 管理端静态资源
    admin_path = os.path.join(_frontend_dir(), "admin_app", safe)
    if os.path.isfile(admin_path) and _is_safe_path(os.path.join(_frontend_dir(), "admin_app"), admin_path):
        with open(admin_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    # 公共静态资源
    public_path = os.path.join(_frontend_dir(), "public", safe)
    if os.path.isfile(public_path) and _is_safe_path(os.path.join(_frontend_dir(), "public"), public_path):
        with open(public_path, "rb") as f:
            data = f.read()
        mt, _ = guess_type(safe)
        return Response(content=data, media_type=mt or "application/octet-stream")

    return Response(content="Not Found", status_code=404)


@app.get("/uploads/{file_path:path}", response_class=Response)
def serve_upload(file_path: str):
    """用户上传文件 /uploads/*（支持子目录）"""
    safe = file_path.replace("\\", "/").lstrip("/")
    # 防止路径遍历攻击
    if ".." in safe:
        return Response(content="Forbidden", status_code=403)

    upload_path = os.path.join(_uploads_dir(), safe)
    if os.path.isfile(upload_path) and _is_safe_path(_uploads_dir(), upload_path):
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
        port=80,
        reload=False,
        log_level="info",
    )

