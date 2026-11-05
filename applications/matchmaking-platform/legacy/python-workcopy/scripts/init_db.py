#!/usr/bin/env python3
"""
scripts/init_db.py - 数据库一次性初始化脚本

功能：
  1. 创建缺失的表（admins / user_login_stats）
  2. 补充 orders 表缺失字段（out_trade_no / paid_at）
  3. 初始化省份 / 城市种子数据

用法：cd integrated_project && python scripts/init_db.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql
from pymysql.cursors import DictCursor

from core.config import MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB


def get_conn():
    return pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4",
        cursorclass=DictCursor,
    )


# ── 1. admins 表 ──────────────────────────────────────────────────────────────
def create_admins_table(cur):
    cur.execute("SHOW TABLES LIKE 'admins'")
    if cur.fetchone():
        print("[skip] admins 表已存在")
    else:
        cur.execute("""
            CREATE TABLE admins (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) NOT NULL UNIQUE,
                password_hash VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        """)
        print("[ok]   admins 表创建成功")


# ── 2. user_login_stats 表 ───────────────────────────────────────────────────
def create_user_login_stats(cur):
    cur.execute("""
        CREATE TABLE IF NOT EXISTS user_login_stats (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL COMMENT '用户id',
            first_register_time DATETIME DEFAULT NULL COMMENT '首次注册时间',
            login_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '每次登录时间',
            purchased_service TINYINT(1) DEFAULT 0 COMMENT '本次登录是否购买服务 0否1是',
            payment_success TINYINT(1) DEFAULT 0 COMMENT '是否付款成功 0否1是'
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)
    print("[ok]   user_login_stats 表就绪")


# ── 3. orders 表补充字段 ─────────────────────────────────────────────────────
def patch_orders_table(cur):
    cur.execute("DESCRIBE orders")
    cols = {r["Field"] for r in cur.fetchall()}
    added = []
    fields = {
        "out_trade_no": "VARCHAR(64) DEFAULT NULL COMMENT '支付订单号'",
        "paid_at":      "DATETIME DEFAULT NULL COMMENT '支付时间'",
    }
    for field, defn in fields.items():
        if field not in cols:
            cur.execute(f"ALTER TABLE orders ADD COLUMN {field} {defn}")
            added.append(field)
    if added:
        print(f"[ok]   orders 新增字段: {added}")
    else:
        print("[skip] orders 表字段已完整")


# ── 4. 省份 / 城市数据 ─────────────────────────────────────────────────────
PROVINCES = [
    (1,"北京"),(2,"天津"),(3,"河北"),(4,"山西"),(5,"内蒙古"),
    (6,"辽宁"),(7,"吉林"),(8,"黑龙江"),(9,"上海"),(10,"江苏"),
    (11,"浙江"),(12,"安徽"),(13,"福建"),(14,"江西"),(15,"山东"),
    (16,"河南"),(17,"湖北"),(18,"湖南"),(19,"广东"),(20,"广西"),
    (21,"海南"),(22,"重庆"),(23,"四川"),(24,"贵州"),(25,"云南"),
    (26,"西藏"),(27,"陕西"),(28,"甘肃"),(29,"青海"),(30,"宁夏"),
    (31,"新疆"),(32,"台湾"),
]

CITIES = {
    1:  [(1,"东城区"),(2,"西城区"),(3,"朝阳区"),(4,"丰台区"),(5,"石景山区"),(6,"海淀区"),(7,"通州区")],
    19: [(100,"广州"),(101,"深圳"),(102,"珠海"),(103,"东莞"),(104,"佛山"),(105,"中山")],
}


def init_regions(cur):
    for pid, pname in PROVINCES:
        cur.execute(
            "INSERT INTO provinces (id, name) VALUES (%s, %s) "
            "ON DUPLICATE KEY UPDATE name=VALUES(name)",
            (pid, pname)
        )
    print(f"[ok]   省份数据就绪 ({len(PROVINCES)} 条)")

    total = 0
    for province_id, cities in CITIES.items():
        for cid, cname in cities:
            cur.execute(
                "INSERT INTO cities (id, province_id, name) VALUES (%s, %s, %s) "
                "ON DUPLICATE KEY UPDATE name=VALUES(name)",
                (cid, province_id, cname)
            )
            total += 1
    print(f"[ok]   城市数据就绪 ({total} 条)")


# ── 主流程 ──────────────────────────────────────────────────────────────────
def main():
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            create_admins_table(cur)
            create_user_login_stats(cur)
            patch_orders_table(cur)
            init_regions(cur)
        conn.commit()
        print("\n✅ 数据库初始化完成")
    except Exception as e:
        conn.rollback()
        print(f"\n❌ 初始化失败: {e}")
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
