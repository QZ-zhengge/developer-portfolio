"""
app/core/security.py - 旧模块兼容层

此文件已废弃，实际实现迁移到根目录 core/security.py
"""
from core.security import (
    hash_password, verify_password,
    create_user_token, create_admin_token, decode_token,
    verify_admin, get_current_user, bearer,
)

__all__ = [
    "hash_password", "verify_password",
    "create_user_token", "create_admin_token", "decode_token",
    "verify_admin", "get_current_user", "bearer",
]
