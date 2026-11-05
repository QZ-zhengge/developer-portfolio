#!/usr/bin/env python3
"""
run_exe.py - PyInstaller 打包后启动入口

在 PyInstaller 冻结模式下，所有模块已打包为 PYZ，
直接 import main 会通过 PyInstaller 的模块查找机制从 PYZ 加载。
"""
import sys
import os


if getattr(sys, "frozen", False):
    _MEIPASS = sys._MEIPASS
    _app_dir = os.path.join(_MEIPASS, "app")
    for _p in (_MEIPASS, _app_dir):
        if _p not in sys.path:
            sys.path.insert(0, _p)


def run():
    import main
    import uvicorn

    uvicorn.run(
        main.app,
        host="0.0.0.0",
        port=8080,
        log_level="info",
    )


if __name__ == "__main__":
    run()
