"""
app/static_assets.py - 旧模块兼容层

此文件已废弃，静态资源已迁移到 frontend/ 目录
"""
# 兼容：返回新的前端 HTML 文件路径
import os

def _frontend_dir():
    from core import PROJECT_ROOT
    return os.path.join(PROJECT_ROOT, "frontend")


def get_index_html() -> bytes:
    path = os.path.join(_frontend_dir(), "user_app", "index.html")
    with open(path, "rb") as f:
        return f.read()


def get_admin_html() -> bytes:
    path = os.path.join(_frontend_dir(), "admin_app", "index.html")
    with open(path, "rb") as f:
        return f.read()


def get_agreement_html() -> bytes:
    path = os.path.join(_frontend_dir(), "public", "agreement.html")
    with open(path, "rb") as f:
        return f.read()
