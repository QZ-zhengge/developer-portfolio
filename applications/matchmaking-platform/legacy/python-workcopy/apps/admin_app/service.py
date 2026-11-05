"""
apps/admin_app/service.py - 管理端业务逻辑层
"""
from __future__ import annotations

from typing import Dict, Any, List, Optional

from core import get_sync_conn, hash_password, verify_password, create_admin_token
from core.config import HARDCODED_ADMIN
from core.security import bearer


def admin_login(username: str, password: str) -> Dict[str, Any]:
    """
    管理员登录验证
    优先验证硬编码管理员，再验证数据库管理员
    """
    # 硬编码管理员验证
    if username == HARDCODED_ADMIN["username"]:
        if verify_password(password, HARDCODED_ADMIN["password_hash"]):
            return {"access_token": create_admin_token(), "username": username}

    # 数据库管理员验证
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM `admins` WHERE `username` = %s",
                (username,),
            )
            admin = cur.fetchone()
        if admin and verify_password(password, admin["password_hash"]):
            return {"access_token": create_admin_token(), "username": username}
    finally:
        conn.close()

    return None


def get_all_tables() -> List[str]:
    """获取所有表名"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            return [list(r.values())[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_table_columns(table: str) -> List[Dict[str, Any]]:
    """获取表字段定义"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SHOW COLUMNS FROM `{table}`")
            return cur.fetchall()
    finally:
        conn.close()


def get_table_data(table: str, province_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """获取表数据"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            if table == "cities" and province_id:
                cur.execute(
                    "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
                    (province_id,),
                )
            else:
                cur.execute(f"SELECT * FROM `{table}` LIMIT 500")
            return cur.fetchall()
    finally:
        conn.close()


def update_record(table: str, record_id: int, data: Dict[str, Any]) -> int:
    """更新记录，返回受影响的行数"""
    if "password" in data:
        data["password_hash"] = hash_password(data.pop("password"))
    elif "password_hash" in data and not data["password_hash"].startswith("$"):
        data["password_hash"] = hash_password(data["password_hash"])

    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            clause = ", ".join(f"`{k}` = %s" for k in data)
            cur.execute(
                f"UPDATE `{table}` SET {clause} WHERE `id` = %s",
                [*data.values(), record_id],
            )
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()


def delete_record(table: str, record_id: int) -> int:
    """删除记录，返回受影响的行数"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(f"DELETE FROM `{table}` WHERE `id` = %s", (record_id,))
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()


def insert_record(table: str, data: Dict[str, Any]) -> int:
    """插入记录，返回新记录ID"""
    if "password" in data:
        data["password_hash"] = hash_password(data.pop("password"))

    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cols = ", ".join(f"`{k}`" for k in data)
            marks = ", ".join(["%s"] * len(data))
            cur.execute(
                f"INSERT INTO `{table}` ({cols}) VALUES ({marks})",
                list(data.values()),
            )
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def get_online_config() -> Dict[str, int]:
    """获取在线人数配置"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT config_key, config_value FROM `site_config`"
            )
            cfg = {r["config_key"]: int(r["config_value"]) for r in cur.fetchall()}
        return {
            "online_min": cfg.get("online_min", 1000),
            "online_max": cfg.get("online_max", 5000),
            "online_count": cfg.get("online_count", 3000),
        }
    finally:
        conn.close()


def update_site_config(key: str, value: str) -> None:
    """更新站点配置"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE `site_config` SET `config_value` = %s WHERE `config_key` = %s",
                (value, key),
            )
            conn.commit()
    finally:
        conn.close()


def get_admins() -> List[Dict[str, Any]]:
    """获取管理员列表"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, username, created_at FROM `admins` ORDER BY id")
            return cur.fetchall()
    finally:
        conn.close()


def create_admin(username: str, password: str) -> int:
    """创建管理员"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM `admins` WHERE `username` = %s",
                (username,),
            )
            if cur.fetchone():
                raise ValueError("用户名已存在")
            password_hash = hash_password(password)
            cur.execute(
                "INSERT INTO `admins` (`username`, `password_hash`) VALUES (%s, %s)",
                (username, password_hash),
            )
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def delete_admin(admin_id: int) -> int:
    """删除管理员"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM `admins` WHERE `id` = %s", (admin_id,))
            conn.commit()
            return cur.rowcount
    finally:
        conn.close()


def get_provinces() -> List[Dict[str, Any]]:
    """获取省份列表"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM `provinces` ORDER BY id")
            return cur.fetchall()
    finally:
        conn.close()


def get_cities_by_province(province_id: int) -> List[Dict[str, Any]]:
    """获取省份下的城市"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
                (province_id,),
            )
            return cur.fetchall()
    finally:
        conn.close()
