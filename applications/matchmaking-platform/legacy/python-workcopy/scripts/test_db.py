#!/usr/bin/env python3
"""
test_db.py - 验证数据库连通性
用法：cd integrated_project && python scripts/test_db.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from app.core.config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB


def main():
    try:
        conn = pymysql.connect(
            host=MYSQL_HOST, port=MYSQL_PORT,
            user=MYSQL_USER, password=MYSQL_PASSWORD,
            database=MYSQL_DB, charset="utf8mb4"
        )
        print(f"✅ 数据库连接成功 ({MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB})")
        cur = conn.cursor()
        cur.execute("SHOW TABLES")
        tables = [list(t)[0] for t in cur.fetchall()]
        print(f"   表列表: {tables}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
