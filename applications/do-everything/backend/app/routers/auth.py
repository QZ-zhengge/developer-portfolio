"""认证路由：注册、登录。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ..auth import create_access_token, hash_password, verify_password
from ..config import settings
from ..database import get_conn
from ..deps import get_current_user, get_user_used_bytes
from ..models import LoginIn, RegisterIn, TokenOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn) -> TokenOut:
    with get_conn() as conn:
        if conn.execute("SELECT 1 FROM users WHERE username = ?", (body.username,)).fetchone():
            raise HTTPException(status_code=409, detail="用户名已存在")
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, quota_bytes) VALUES (?, ?, ?)",
            (body.username, hash_password(body.password), settings.user_quota_bytes),
        )
        user_id = cur.lastrowid
        used = 0
    token = create_access_token(body.username, {"uid": user_id})
    return TokenOut(
        access_token=token,
        username=body.username,
        quota_bytes=settings.user_quota_bytes,
        used_bytes=used,
    )


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn) -> TokenOut:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?", (body.username,)
        ).fetchone()
        if not row or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="用户名或密码错误")
        used = get_user_used_bytes(conn, row["id"])
        quota = int(row["quota_bytes"])
    token = create_access_token(row["username"], {"uid": row["id"]})
    return TokenOut(
        access_token=token,
        username=row["username"],
        quota_bytes=quota,
        used_bytes=used,
    )


@router.get("/me", response_model=TokenOut)
def me(user: dict = Depends(get_current_user)) -> TokenOut:
    with get_conn() as conn:
        used = get_user_used_bytes(conn, user["id"])
    token = create_access_token(user["username"], {"uid": user["id"]})
    return TokenOut(
        access_token=token,
        username=user["username"],
        quota_bytes=int(user["quota_bytes"]),
        used_bytes=used,
    )
