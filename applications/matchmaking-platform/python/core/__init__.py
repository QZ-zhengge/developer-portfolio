"""
core/__init__.py - Core 模块统一导出

提供一站式导入，简化各应用层的引用：
    from core import get_pool, hash_password, send_verify_code, AppException
"""
from core.config import (
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB,
    SECRET_KEY, ALGORITHM,
    USER_TOKEN_EXPIRE_MINUTES, ADMIN_TOKEN_EXPIRE_HOURS,
    HARDCODED_ADMIN,
    SMS_ACCESS_KEY_ID, SMS_ACCESS_KEY_SECRET,
    SMS_SIGN_NAME, SMS_TEMPLATE_CODE, SMS_REGION_ID,
    CORS_ORIGINS,
    ONLINE_MIN, ONLINE_MAX, ONLINE_COUNT,
    DEFAULT_PORT, ADMIN_PORT,
    PROJECT_ROOT,
    static_dir, uploads_dir,
    user_app_static_dir, admin_app_static_dir,
    validate_config,
)
from core.database import (
    init_pool,
    get_pool,
    close_pool,
    get_sync_conn,
)
from core.security import (
    hash_password,
    verify_password,
    create_user_token,
    create_admin_token,
    decode_token,
    decode_token_strict,
    TokenExpiredError,
    TokenInvalidError,
    verify_admin,
    verify_token,
    get_current_user,
    bearer,
)
from core.sms import send_verify_code
from core.exceptions import (
    AppException,
    UnauthorizedException,
    InvalidTokenException,
    AdminPasswordException,
    ForbiddenException,
    NotFoundException,
    AlreadyExistsException,
    ValidationException,
    SmsException,
    DatabaseException,
    PaymentException,
    MatchingException,
)

__all__ = [
    # config
    "MYSQL_HOST", "MYSQL_PORT", "MYSQL_USER", "MYSQL_PASSWORD", "MYSQL_DB",
    "SECRET_KEY", "ALGORITHM",
    "USER_TOKEN_EXPIRE_MINUTES", "ADMIN_TOKEN_EXPIRE_HOURS",
    "HARDCODED_ADMIN",
    "SMS_ACCESS_KEY_ID", "SMS_ACCESS_KEY_SECRET",
    "SMS_SIGN_NAME", "SMS_TEMPLATE_CODE", "SMS_REGION_ID",
    "CORS_ORIGINS",
    "ONLINE_MIN", "ONLINE_MAX", "ONLINE_COUNT",
    "DEFAULT_PORT", "ADMIN_PORT",
    "PROJECT_ROOT",
    "static_dir", "uploads_dir",
    "user_app_static_dir", "admin_app_static_dir",
    "validate_config",
    # database
    "init_pool", "get_pool", "close_pool", "get_sync_conn",
    # security
    "hash_password", "verify_password",
    "create_user_token", "create_admin_token",
    "decode_token", "decode_token_strict",
    "TokenExpiredError", "TokenInvalidError",
    "verify_admin", "verify_token", "get_current_user",
    "bearer",
    # sms
    "send_verify_code",
    # exceptions
    "AppException",
    "UnauthorizedException", "InvalidTokenException", "AdminPasswordException",
    "ForbiddenException",
    "NotFoundException", "AlreadyExistsException",
    "ValidationException",
    "SmsException", "DatabaseException", "PaymentException", "MatchingException",
]
