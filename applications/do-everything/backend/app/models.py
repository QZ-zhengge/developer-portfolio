"""Pydantic 数据模型。"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=128)


class LoginIn(BaseModel):
    username: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    quota_bytes: int
    used_bytes: int


class AIConfigIn(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    base_url: str = Field(min_length=1)
    api_key: str = Field(min_length=1)
    model: str = Field(min_length=1)
    extra: dict[str, Any] | None = None


class AIConfigOut(BaseModel):
    id: int
    name: str
    base_url: str
    api_key: str  # 解密后返回给前端（仅在用户请求时）
    model: str
    extra: dict[str, Any] | None = None
    created_at: str


class AIConfigSummary(BaseModel):
    id: int
    name: str
    base_url: str
    model: str
    created_at: str


class FileOut(BaseModel):
    id: int
    filename: str
    size: int
    mime_type: str | None
    kind: str | None
    created_at: str


class QuotaOut(BaseModel):
    quota_bytes: int
    used_bytes: int
    free_bytes: int
