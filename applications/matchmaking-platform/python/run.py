#!/usr/bin/env python3
"""
run.py - 启动动融配对平台（统一入口）

用法：cd integrated_project && python run.py

访问地址：
  首页:     http://localhost/
  用户端:   http://localhost/user
  管理端:   http://localhost/admin
"""
import subprocess
import sys
import os


def main():
    project_root = os.path.dirname(os.path.abspath(__file__))

    print("=" * 55)
    print("  动融配对平台 v2.0  (端口 80)")
    print("=" * 55)
    print("  首页:     http://localhost/")
    print("  用户端:   http://localhost/user")
    print("  管理端:   http://localhost/admin")
    print("  默认管理员: admin / guojiaqi")
    print("-" * 55)
    print("  首次部署请先运行：")
    print("    pip install -r requirements.txt")
    print("    python scripts/init_db.py")
    print("=" * 55)

    cmd = [
        sys.executable, "-m", "uvicorn",
        "main:app",
        "--host", "0.0.0.0",
        "--port", "80",
    ]

    print("\n启动中...\n")
    proc = subprocess.Popen(cmd, cwd=project_root)
    print(f"PID: {proc.pid}  (Ctrl+C 停止)")
    print("-" * 55)

    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\n正在停止服务...")
        proc.terminate()


if __name__ == "__main__":
    main()
