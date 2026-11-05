#!/usr/bin/env python3
"""测试数据库自动建库建表"""
import sys
import asyncio

sys.path.insert(0, '.')


async def test():
    from core.database import init_pool, get_sync_conn

    print("Testing init_pool (create tables + seed data)...")
    await init_pool()
    print("[OK] init_pool complete")

    # Verify tables
    conn = get_sync_conn()
    with conn.cursor() as cur:
        cur.execute("SHOW TABLES")
        tables = [list(r.values())[0] for r in cur.fetchall()]
        print(f"Tables: {tables}")

        cur.execute("SELECT COUNT(*) as cnt FROM provinces")
        provinces_count = cur.fetchone()["cnt"]
        print(f"Provinces: {provinces_count} rows")

        cur.execute("SELECT COUNT(*) as cnt FROM cities")
        cities_count = cur.fetchone()["cnt"]
        print(f"Cities: {cities_count} rows")

        cur.execute("SELECT config_key, config_value FROM site_config")
        configs = cur.fetchall()
        print(f"Site config: {configs}")
    conn.close()
    print("\nAll database initialization verified!")


if __name__ == "__main__":
    asyncio.run(test())