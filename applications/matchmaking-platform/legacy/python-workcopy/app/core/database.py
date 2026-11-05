"""
app/core/database.py - 旧模块兼容层

此文件已废弃，实际实现迁移到根目录 core/database.py
"""
from core.database import (
    init_pool, get_pool, close_pool, get_sync_conn,
)

__all__ = ["init_pool", "get_pool", "close_pool", "get_sync_conn"]
