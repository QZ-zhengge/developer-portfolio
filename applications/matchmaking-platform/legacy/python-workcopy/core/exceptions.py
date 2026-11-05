"""
core/exceptions.py - 全局自定义异常
每个应用可以定义自己的异常，但通用异常统一在此管理
"""
from typing import Any, Optional


class AppException(Exception):
    """应用异常基类"""
    def __init__(self, code: int, message: str, data: Optional[Any] = None):
        self.code = code
        self.message = message
        self.data = data
        super().__init__(message)

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "data": self.data,
        }


# ── 认证异常 ──────────────────────────────────────────────────────────────────
class UnauthorizedException(AppException):
    """未授权（401）"""
    def __init__(self, message: str = "未授权，请先登录"):
        super().__init__(401, message)


class InvalidTokenException(UnauthorizedException):
    """Token无效或已过期"""
    def __init__(self, message: str = "认证令牌无效"):
        super().__init__(message)


class AdminPasswordException(UnauthorizedException):
    """管理员密码错误"""
    def __init__(self, message: str = "用户名或密码错误"):
        super().__init__(message)


# ── 权限异常 ──────────────────────────────────────────────────────────────────
class ForbiddenException(AppException):
    """禁止访问（403）"""
    def __init__(self, message: str = "权限不足"):
        super().__init__(403, message)


# ── 资源异常 ──────────────────────────────────────────────────────────────────
class NotFoundException(AppException):
    """资源不存在（404）"""
    def __init__(self, resource: str = "资源", message: Optional[str] = None):
        super().__init__(404, message or f"{resource}不存在")


class AlreadyExistsException(AppException):
    """资源已存在（409）"""
    def __init__(self, resource: str = "资源", message: Optional[str] = None):
        super().__init__(409, message or f"{resource}已存在")


# ── 业务异常 ──────────────────────────────────────────────────────────────────
class ValidationException(AppException):
    """数据校验失败（422）"""
    def __init__(self, message: str = "数据校验失败"):
        super().__init__(422, message)


class SmsException(AppException):
    """短信服务异常（500）"""
    def __init__(self, message: str = "短信服务异常"):
        super().__init__(500, message)


class DatabaseException(AppException):
    """数据库异常（500）"""
    def __init__(self, message: str = "数据库操作异常"):
        super().__init__(500, message)


class PaymentException(AppException):
    """支付异常（500）"""
    def __init__(self, message: str = "支付处理异常"):
        super().__init__(500, message)


class MatchingException(AppException):
    """匹配异常（500）"""
    def __init__(self, message: str = "匹配服务异常"):
        super().__init__(500, message)
