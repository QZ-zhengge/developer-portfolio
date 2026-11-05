"""应用配置：密钥、路径、配额等。"""
from __future__ import annotations

import os
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8000

    jwt_secret: str = "change-me-jwt-secret-please-use-a-long-random-string"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7

    master_key: str = ""

    user_quota_bytes: int = 2 * 1024 * 1024 * 1024

    db_host: str = "127.0.0.1"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "aichat"

    storage_root: Path = Path("")

    cors_origins: list[str] = ["*"]


settings = Settings()

if settings.storage_root.as_posix():
    _storage_path = settings.storage_root
else:
    _storage_path = Path(__file__).resolve().parent.parent / "data" / "storage"
settings.storage_root = _storage_path

os.makedirs(settings.storage_root, exist_ok=True)
