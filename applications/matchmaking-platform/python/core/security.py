"""
core/security.py - 安全工具：密码哈希、JWT 签发与验证

职责清晰：
- 密码哈希（passlib / pbkdf2_sha256）
- Token 签发与验证（python-jose）
- FastAPI 依赖项（Bearer Token 校验）
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Any

from jose import jwt, ExpiredSignatureError, JWTError
from passlib.context import CryptContext
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from core.config import SECRET_KEY, ALGORITHM, USER_TOKEN_EXPIRE_MINUTES, ADMIN_TOKEN_EXPIRE_HOURS

# ── 密码加密上下文 ─────────────────────────────────────────────────────────────
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
bearer = HTTPBearer()


# ── 密码操作 ───────────────────────────────────────────────────────────────────
def hash_password(raw: str) -> str:
    """哈希密码"""
    return pwd_context.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    """验证密码"""
    return pwd_context.verify(raw, hashed)


# ── Token 操作 ─────────────────────────────────────────────────────────────────
def create_user_token(user_id: int, username: str) -> str:
    """签发用户 JWT"""
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": "user",
        "exp": datetime.utcnow() + timedelta(minutes=USER_TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_admin_token() -> str:
    """签发管理员 JWT"""
    payload = {
        "role": "admin",
        "exp": datetime.utcnow() + timedelta(hours=ADMIN_TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


class TokenExpiredError(Exception):
    """Token 已过期"""


class TokenInvalidError(Exception):
    """Token 无效（格式错误或签名不匹配）"""


def decode_token(token: str) -> Dict[str, Any]:
    """解析 JWT，返回 payload dict；解析失败返回空 dict（兼容旧调用方）"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError:
        return {}
    except JWTError:
        return {}


def decode_token_strict(token: str) -> Dict[str, Any]:
    """解析 JWT，过期抛 TokenExpiredError，无效抛 TokenInvalidError，成功返回 payload"""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except ExpiredSignatureError:
        raise TokenExpiredError("Token 已过期，请重新登录")
    except JWTError:
        raise TokenInvalidError("Token 无效，请重新登录")


# ── FastAPI 依赖项 ─────────────────────────────────────────────────────────────
def verify_admin(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> Dict[str, Any]:
    """FastAPI 依赖：验证管理员身份
    - Token 过期 / 无效 → 401 Unauthorized（前端应跳转到登录页）
    - Token 有效但 role != admin → 403 Forbidden
    """
    try:
        payload = decode_token_strict(creds.credentials)
    except TokenExpiredError as e:
        raise HTTPException(status_code=401, detail=str(e))
    except TokenInvalidError as e:
        raise HTTPException(status_code=401, detail=str(e))
    if payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="无访问权限")
    return payload


async def get_current_user(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> Dict[str, Any]:
    """FastAPI 依赖：获取当前登录用户（需配合数据库查询）"""
    payload = decode_token(creds.credentials)
    user_id = payload.get("sub")
    if not user_id or payload.get("role") != "user":
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    return {"user_id": int(user_id), "username": payload.get("username")}


def verify_token(creds: HTTPAuthorizationCredentials = Depends(bearer)) -> Dict[str, Any]:
    """FastAPI 依赖：验证任意有效 Token"""
    payload = decode_token(creds.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    return payload
