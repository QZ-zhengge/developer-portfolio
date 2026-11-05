"""
core/config.py - 全局配置管理

所有配置项从环境变量读取，提供默认值用于本地开发。
生产环境必须通过环境变量注入敏感信息。

示例 .env 文件：
    MYSQL_HOST=localhost
    MYSQL_PORT=3306
    MYSQL_USER=root
    MYSQL_PASSWORD=guojiaqi
    MYSQL_DB=match_db
    SECRET_KEY=your-secret-key-change-me
    ADMIN_PASSWORD_HASH=$pbkdf2-sha256$29000$...
    SMS_ACCESS_KEY_ID=your_key_id
    SMS_ACCESS_KEY_SECRET=your_key_secret
    SMS_SIGN_NAME=动融体育科技有限公司
    SMS_TEMPLATE_CODE=SMS_505670015
"""
from __future__ import annotations

import os
from typing import List, Optional

# 自动加载项目根目录的 .env 文件（优先级：系统环境变量 > .env > 代码默认值）
from dotenv import load_dotenv
_dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.isfile(_dotenv_path):
    load_dotenv(_dotenv_path, override=False)  # 不覆盖已有的系统环境变量

# ── 数据库配置 ────────────────────────────────────────────────────────────────
MYSQL_HOST: str = os.getenv("MYSQL_HOST", "192.0.2.1")
MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "CHANGE_ME")
MYSQL_DB: str = os.getenv("MYSQL_DB", "match_db")

# ── JWT配置 ───────────────────────────────────────────────────────────────────
# SECRET_KEY 至少需要 32 字节才能满足 HS256 安全要求（RFC 7518 Section 3.2）
# 生产环境务必通过环境变量注入强随机值，例如：
#   python -c "import secrets; print(secrets.token_hex(32))"
SECRET_KEY: str = os.getenv("SECRET_KEY", "CHANGE_ME")
ALGORITHM: str = "HS256"
USER_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("USER_TOKEN_EXPIRE_MINUTES", "30"))
ADMIN_TOKEN_EXPIRE_HOURS: int = int(os.getenv("ADMIN_TOKEN_EXPIRE_HOURS", "24"))

# ── 硬编码管理员密码哈希（原文: guojiaqi）────────────────────────────────────
# 使用 passlib 生成，格式：$pbkdf2-sha256$<iterations>$<salt>$<hash>
HARDCODED_ADMIN = {
    "username": "admin",
    # 密码原文 guojiaqi 的 PBKDF2-SHA256 哈希（29000次迭代）
    "password_hash": os.getenv(
        "ADMIN_PASSWORD_HASH",
        "$pbkdf2-sha256$29000$KiVkrHWOcW5t7T1HiJHy3g$IaT.eJ019jtGOf9JamTOBc9pE08gAEdpQ5n.HyKSYGI"
    ),
}

# ── 阿里云短信配置 ────────────────────────────────────────────────────────────
# 注意：生产环境强烈建议通过环境变量注入，不要硬编码在代码中
SMS_ACCESS_KEY_ID: str = os.getenv(
    "SMS_ACCESS_KEY_ID",
    "LTAI5t5iGtnF2AAozovroZPm",   # 阿里云 AccessKey ID
)
SMS_ACCESS_KEY_SECRET: str = os.getenv(
    "SMS_ACCESS_KEY_SECRET",
    "7Tu76PVDsnJfjQs4ieCkVQeVx9xuPZ",  # 阿里云 AccessKey Secret
)
SMS_SIGN_NAME: str = os.getenv("SMS_SIGN_NAME", "动融体育科技有限公司")
SMS_TEMPLATE_CODE: str = os.getenv("SMS_TEMPLATE_CODE", "SMS_505670015")
SMS_REGION_ID: str = os.getenv("SMS_REGION_ID", "cn-hangzhou")

# ── CORS配置 ───────────────────────────────────────────────────────────────────
CORS_ORIGINS: List[str] = os.getenv("CORS_ORIGINS", "*").split(",")

# ── 站点配置（在线人数）────────────────────────────────────────────────────────
ONLINE_MIN: int = int(os.getenv("ONLINE_MIN", "1000"))
ONLINE_MAX: int = int(os.getenv("ONLINE_MAX", "5000"))
ONLINE_COUNT: int = int(os.getenv("ONLINE_COUNT", "3000"))

# ── 服务端口配置 ───────────────────────────────────────────────────────────────
DEFAULT_PORT: int = int(os.getenv("DEFAULT_PORT", "80"))
ADMIN_PORT: int = int(os.getenv("ADMIN_PORT", "8010"))

# ── 微信登录配置 ─────────────────────────────────────────────────────────────
# 请替换为你的微信公众号 AppID 和 AppSecret
# 申请地址：https://mp.weixin.qq.com/
WECHAT_APP_ID: str = os.getenv("WECHAT_APP_ID", "")
WECHAT_APP_SECRET: str = os.getenv("WECHAT_APP_SECRET", "")
# 微信 OAuth 回调地址（需要在微信公众号后台配置授权回调域名）
WECHAT_OAUTH_REDIRECT_URI: str = os.getenv(
    "WECHAT_OAUTH_REDIRECT_URI",
    "https://your-domain.com/api/wechat/callback"
)
# JS-SDK 签名Token（与四川政务服务网的Token一致）
WECHAT_JS_TOKEN: str = os.getenv("WECHAT_JS_TOKEN", "")
WECHAT_TOKEN_URL: str = "https://api.weixin.qq.com/cgi-bin/token"
WECHAT_PHONE_URL: str = "https://api.weixin.qq.com/wxagateway/util/jscode2session" 

# ── 路径配置（动态计算，支持 PyInstaller 冻结） ─────────────────────────────────
def _get_project_root() -> str:
    import sys
    if getattr(sys, "frozen", False):
        # frozen 模式：sys._MEIPASS 已经是项目根目录
        return sys._MEIPASS
    # 非冻结：从 core/ 向上两级
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PROJECT_ROOT: str = _get_project_root()


def static_dir() -> str:
    """前端静态文件目录"""
    return os.path.join(PROJECT_ROOT, "frontend")


def uploads_dir() -> str:
    """用户上传文件目录"""
    path = os.path.join(PROJECT_ROOT, "uploads")
    os.makedirs(path, exist_ok=True)
    return path


def user_app_static_dir() -> str:
    """用户端静态文件目录"""
    path = os.path.join(static_dir(), "user_app")
    os.makedirs(path, exist_ok=True)
    return path


def admin_app_static_dir() -> str:
    """管理端静态文件目录"""
    path = os.path.join(static_dir(), "admin_app")
    os.makedirs(path, exist_ok=True)
    return path


# ── 验证必要配置 ─────────────────────────────────────────────────────────────
def validate_config() -> List[str]:
    """返回缺失的必填配置项列表"""
    errors = []
    if not SMS_ACCESS_KEY_ID:
        errors.append("SMS_ACCESS_KEY_ID")
    if not SMS_ACCESS_KEY_SECRET:
        errors.append("SMS_ACCESS_KEY_SECRET")
    if SECRET_KEY == "change-me-in-production":
        errors.append("SECRET_KEY (请在生产环境修改)")
    return errors
