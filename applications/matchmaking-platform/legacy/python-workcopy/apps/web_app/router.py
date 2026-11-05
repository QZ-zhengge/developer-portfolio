"""
apps/web_app/router.py - 网站首页/协议路由
"""
from __future__ import annotations

import os

from fastapi import APIRouter
from fastapi.responses import HTMLResponse, RedirectResponse

from core import static_dir

router = APIRouter(tags=["网站"])


@router.get("/", response_class=HTMLResponse)
def index_page():
    """网站首页"""
    path = os.path.join(static_dir(), "public", "welcome.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@router.get("/welcome", response_class=RedirectResponse)
def welcome_redirect():
    """旧路径兼容重定向"""
    return "/"
