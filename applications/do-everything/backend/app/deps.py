"""FastAPI 依赖：从请求头解析 JWT 并返回当前用户。"""
from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import Depends, Header, HTTPException, status

from .auth import decode_token
from .database import get_conn


def get_current_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少或非法的 Authorization 头",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_token(token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="令牌缺少用户信息")

    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    if not row:
        raise HTTPException(status_code=401, detail="用户不存在")
    return dict(row)


CurrentUser = Depends(get_current_user)


def get_user_used_bytes(conn: sqlite3.Connection, user_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(SUM(size), 0) AS total FROM files WHERE user_id = ?", (user_id,)
    ).fetchone()
    return int(row["total"] or 0)
