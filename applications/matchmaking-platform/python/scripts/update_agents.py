#!/usr/bin/env python3
"""
update_agents.py - 批量更新 agents 表的 region 字段
用法：cd integrated_project && python scripts/update_agents.py <表名>
示例：python scripts/update_agents.py agents
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from app.core.config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB


def main():
    if len(sys.argv) < 2:
        print("用法: python scripts/update_agents.py <表名>")
        print("示例: python scripts/update_agents.py agents")
        sys.exit(1)

    table = sys.argv[1]
    conn = pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4"
    )
    cur = conn.cursor()

    cur.execute(f"""
        SELECT a.id, a.city_id, c.name AS city_name, p.name AS province_name
        FROM `{table}` a
        LEFT JOIN cities c ON a.city_id = c.id
        LEFT JOIN provinces p ON c.province_id = p.id
        WHERE a.region IS NULL OR a.region = ''
        LIMIT 100
    """)
    agents = cur.fetchall()
    print(f"找到 {len(agents)} 条需要更新的记录")

    for agent in agents:
        agent_id     = agent[0]
        city_name    = agent[2] or ""
        province_name = agent[3] or ""
        region       = f"{province_name} {city_name}".strip()
        cur.execute(f"UPDATE `{table}` SET region=%s WHERE id=%s", (region, agent_id))
        print(f"  更新 #{agent_id}: {region}")

    conn.commit()
    cur.close()
    conn.close()
    print("完成!")


if __name__ == "__main__":
    main()
