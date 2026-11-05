"""
app/api/user.py - 旧模块兼容层

此文件已废弃，实际用户端 API 迁移到根目录 apps/user_app/router.py
"""
# 向后兼容：重新导出
from apps.user_app.router import router as user_router

__all__ = ["user_router"]
