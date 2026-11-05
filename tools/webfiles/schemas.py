"""Pydantic 模型定义"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class UserLogin(BaseModel):
    """登录请求"""
    username: str
    password: str


class UserCreate(BaseModel):
    """创建用户请求"""
    username: str
    password: str


class UserResponse(BaseModel):
    """用户响应"""
    id: int
    username: str
    role: str
    is_active: int
    created_at: datetime
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token响应"""
    access_token: str
    token_type: str = "bearer"


class FileInfo(BaseModel):
    """文件信息响应"""
    name: str
    path: str
    is_folder: bool
    size: int
    modified_time: str


class FileListResponse(BaseModel):
    """文件列表响应"""
    current_path: str
    parent_path: Optional[str]
    items: list[FileInfo]
    total_count: int


class UploadResponse(BaseModel):
    """上传响应"""
    success: bool
    message: str
    file_name: str
    file_path: str


class DeleteResponse(BaseModel):
    """删除响应"""
    success: bool
    message: str


class LogEntry(BaseModel):
    """日志条目"""
    id: int
    username: Optional[str]
    operation: str
    file_name: str
    file_path: str
    ip_address: str
    created_at: datetime
    status: str

    class Config:
        from_attributes = True