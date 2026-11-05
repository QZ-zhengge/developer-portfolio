"""
apps/admin_app/models.py - 管理端 Pydantic 模型
"""
from __future__ import annotations

from typing import Optional, Dict, Any, List
from pydantic import BaseModel


# ── 请求模型 ─────────────────────────────────────────────────────────────────────
class AdminLoginReq(BaseModel):
    username: str
    password: str


class TableUpdateReq(BaseModel):
    data: Dict[str, Any]


class TableInsertReq(BaseModel):
    data: Dict[str, Any]


class OnlineConfigReq(BaseModel):
    online_min: Optional[int] = None
    online_max: Optional[int] = None
    online_count: Optional[int] = None


class ServicePdfReq(BaseModel):
    url: str = ""
    title: str = "服务详情"


class AgreementPdfReq(BaseModel):
    url: str = ""
    title: str = "用户协议"


# ── 响应模型 ─────────────────────────────────────────────────────────────────────
class AdminTokenResp(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class TablesResp(BaseModel):
    tables: List[str]


class TableDataResp(BaseModel):
    data: List[Dict[str, Any]]
    columns: List[Dict[str, Any]]


class OnlineConfigResp(BaseModel):
    online_min: int
    online_max: int
    online_count: int


class AdminsResp(BaseModel):
    admins: List[Dict[str, Any]]


class MessageResp(BaseModel):
    message: str


class InsertResp(BaseModel):
    message: str
    id: int
