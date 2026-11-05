"""
app/api/admin.py - 旧模块兼容层

此文件已废弃，实际管理端 API 迁移到根目录 apps/admin_app/router.py
"""
# 向后兼容：重新导出
from apps.admin_app.router import router as admin_router

__all__ = ["admin_router"]
