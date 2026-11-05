# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置
用法: .venv\Scripts\pyinstaller app.spec
产物: dist\dongrong\dongrong.exe（目录模式）
"""

import sys, os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT       = os.path.dirname(os.path.abspath(SPEC))
APP_DIR    = os.path.join(ROOT, "app")
STATIC_DIR = os.path.join(APP_DIR, "static")

# ── 隐藏导入 ────────────────────────────────────────────────────
hiddenimports = [
    # FastAPI / uvicorn 核心
    "fastapi", "starlette", "uvicorn",
    "uvicorn.loops", "uvicorn.loops.auto",
    "uvicorn.protocols", "uvicorn.protocols.http", "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets", "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan", "uvicorn.lifespan.on",
    "jinja2", "python-multipart",

    # 数据库驱动
    "pymysql", "pymysql.cursors", "pymysql.connections",
    "aiomysql", "aiomysql.cursors",
    "cryptography", "cryptography.x509",
    "idna", "cffi",

    # 认证
    "passlib", "passlib.context",
    "jose", "jose.backends", "jose.constants", "jose.exceptions",
    "python_jose", "asn1crypto",

    # 阿里云短信
    "aliyunsdkcore", "aliyunsdkcore.acs_exception",
    "aliyunsdkcore.auth", "aliyunsdkcore.auth.credential",
    "aliyunsdkcore.client", "aliyunsdkcore.exceptions",
    "aliyunsdkcore.profile", "aliyunsdkcore.request",
    "aliyunsdkdysmsapi", "aliyunsdkdysmsapi.request",
    "aliyunsdkdysmsapi.request.v20170525",
]

# 递归收集子模块
for pkg in ["pymysql", "aiomysql", "cryptography", "passlib",
            "jose", "aliyunsdkcore", "aliyunsdkdysmsapi"]:
    try:
        hiddenimports += collect_submodules(pkg)
    except Exception:
        pass

# 收集数据文件（SDK 资源等）
extra_datas = []
for pkg in ["pymysql", "aiomysql", "aliyunsdkcore"]:
    try:
        for _, files in collect_data_files(pkg):
            for src, dst in files:
                extra_datas.append((src, dst))
    except Exception:
        pass

# ── 静态文件收集 ────────────────────────────────────────────────
static_files = []
if os.path.isdir(STATIC_DIR):
    for root_dir, dirs, files in os.walk(STATIC_DIR):
        for file in files:
            src = os.path.join(root_dir, file)
            # 目标路径: app/static/...  (相对于打包根目录)
            rel = os.path.relpath(root_dir, ROOT)
            dst = os.path.join("app", "static" if rel == "app" else rel, file)
            static_files.append((src, dst))

# 根目录 HTML
for fname in ["index.html", "user.html", "admin.html", "agreement.html"]:
    src = os.path.join(APP_DIR, "static", fname)
    if os.path.exists(src):
        static_files.append((src, os.path.join("app", "static", fname)))

# uploads 目录
uploads_src = os.path.join(ROOT, "uploads")
if os.path.isdir(uploads_src):
    for root_dir, dirs, files in os.walk(uploads_src):
        for file in files:
            src = os.path.join(root_dir, file)
            rel = os.path.relpath(root_dir, uploads_src)
            dst = os.path.join("uploads", rel, file)
            static_files.append((src, dst))

static_files += extra_datas

# ── PyInstaller Analysis ─────────────────────────────────────────
a = Analysis(
    [os.path.join(ROOT, "run_exe.py")],
    pathex=[ROOT],
    binaries=[],
    datas=static_files,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "test", "pytest", "setuptools",
        "numpy", "pandas", "matplotlib", "scipy",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="dongrong",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="dongrong4",
)
