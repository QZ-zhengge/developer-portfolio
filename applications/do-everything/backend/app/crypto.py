"""加密工具：使用 Fernet (AES128-CBC + HMAC) 对称加密用户 API key。"""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from .config import settings


def _get_fernet() -> Fernet:
    if settings.master_key:
        key = base64.urlsafe_b64encode(
            hashlib.sha256(settings.master_key.encode("utf-8")).digest()
        )
    else:
        # 启动时随机生成（仅适用于开发，重启后旧数据无法解密）
        if not hasattr(_get_fernet, "_key"):
            _get_fernet._key = Fernet.generate_key()  # type: ignore[attr-defined]
        key = _get_fernet._key  # type: ignore[attr-defined]
    return Fernet(key)


def encrypt(plaintext: str) -> str:
    """加密字符串，返回 base64 字符串。"""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt(ciphertext: str) -> str:
    """解密 base64 字符串。"""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("API key 解密失败：主密钥可能已变更") from exc
