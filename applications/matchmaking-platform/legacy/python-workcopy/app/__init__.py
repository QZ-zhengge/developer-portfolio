"""
app/__init__.py - 旧模块兼容层

保留旧路径导入，使已引用 app.core / app.api 的代码继续工作。
实际实现已迁移到根目录 core/ 和 apps/。
"""
# 代理旧路径导入（向后兼容）
from core.config import (
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB,
    SECRET_KEY, ALGORITHM, HARDCODED_ADMIN,
    SMS_ACCESS_KEY_ID, SMS_ACCESS_KEY_SECRET,
    SMS_SIGN_NAME, SMS_TEMPLATE_CODE, SMS_REGION_ID,
)
from core.database import init_pool, get_pool, close_pool, get_sync_conn
from core.security import (
    hash_password, verify_password,
    create_user_token, create_admin_token, decode_token,
    verify_admin, get_current_user, bearer,
)

__all__ = [
    "MYSQL_HOST", "MYSQL_PORT", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DB",
    "SECRET_KEY", "ALGORITHM", "HARDCODED_ADMIN",
    "SMS_ACCESS_KEY_ID", "SMS_ACCESS_KEY_SECRET",
    "SMS_SIGN_NAME", "SMS_TEMPLATE_CODE", "SMS_REGION_ID",
    "init_pool", "get_pool", "close_pool", "get_sync_conn",
    "hash_password", "verify_password",
    "create_user_token", "create_admin_token", "decode_token",
    "verify_admin", "get_current_user", "bearer",
]
