#!/usr/bin/env python3
"""
自动安装依赖
"""
import subprocess
import sys

def main():
    print("安装依赖...")
    subprocess.check_call([sys.executable, "-m", "pip", "install",
        "fastapi", "uvicorn[standard]", "pymysql", "aiomysql",
        "python-jose[cryptography]", "passlib[pbkdf2]", "pydantic",
        "python-multipart", "-q"
    ])
    print("安装完成!")

if __name__ == "__main__":
    main()