"""
apps/admin_app/service.py - 管理端业务逻辑层
"""
from __future__ import annotations

import re
from typing import Dict, Any, List, Optional

from core import get_sync_conn, hash_password, verify_password, create_admin_token
from core.config import HARDCODED_ADMIN
from core.security import bearer


# ── 安全工具 ────────────────────────────────────────────────────────────────
def _validate_table_name(table: str) -> bool:
    """验证表名是否安全（只允许字母、数字、下划线，防 SQL 注入）"""
    return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', table))


def _validate_column_name(col: str) -> bool:
    """验证列名是否安全（只允许字母、数字、下划线）"""
    return bool(re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', col))


# ── 敏感表字段过滤（管理端查询时自动排除 password_hash 等敏感字段） ────
_SENSITIVE_TABLE_FIELDS: Dict[str, List[str]] = {
    "users": ["id", "username", "phone", "openid", "unionid",
              "nickname", "avatar", "wechat_phone", "created_at"],
    "admins": ["id", "username", "created_at"],
}


def _get_safe_columns(table: str) -> Optional[List[str]]:
    """获取敏感表的安全字段列表，非敏感表返回 None（表示 SELECT *）"""
    if table in _SENSITIVE_TABLE_FIELDS:
        return _SENSITIVE_TABLE_FIELDS[table]
    return None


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
    if not _validate_table_name(table):
        raise ValueError(f"无效的表名: {table}")
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SHOW COLUMNS FROM `{table}`")
            return cur.fetchall()
    finally:
        conn.close()


def get_table_data(table: str, province_id: Optional[int] = None) -> List[Dict[str, Any]]:
    """获取表数据（自动过滤敏感字段）"""
    if not _validate_table_name(table):
        raise ValueError(f"无效的表名: {table}")
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            # 敏感表只返回安全字段
            safe_cols = _get_safe_columns(table)
            if safe_cols:
                cols_str = ", ".join(f"`{c}`" for c in safe_cols)
                base_sql = f"SELECT {cols_str} FROM `{table}`"
            else:
                base_sql = f"SELECT * FROM `{table}`"

            if table == "cities" and province_id:
                cur.execute(f"{base_sql} WHERE `province_id` = %s ORDER BY id", (province_id,))
            else:
                cur.execute(f"{base_sql} LIMIT 500")
            return cur.fetchall()
    finally:
        conn.close()


def update_record(table: str, record_id: int, data: Dict[str, Any]) -> int:
    """更新记录，返回受影响的行数"""
    if not _validate_table_name(table):
        raise ValueError(f"无效的表名: {table}")
    # 校验所有列名
    for k in data:
        if not _validate_column_name(k):
            raise ValueError(f"无效的列名: {k}")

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
    if not _validate_table_name(table):
        raise ValueError(f"无效的表名: {table}")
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
    if not _validate_table_name(table):
        raise ValueError(f"无效的表名: {table}")
    # 校验所有列名
    for k in data:
        if not _validate_column_name(k):
            raise ValueError(f"无效的列名: {k}")
    if "password" in data:
        data["password_hash"] = hash_password(data.pop("password"))
    # 移除自增主键 id，让数据库自动生成
    data.pop("id", None)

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
    """获取在线人数配置（只查在线人数相关的3个 key，避免其他 key 干扰）"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT config_key, config_value FROM `site_config`"
                " WHERE config_key IN ('online_min', 'online_max', 'online_count')"
            )
            rows = cur.fetchall()
        cfg: Dict[str, int] = {}
        for r in rows:
            try:
                cfg[r["config_key"]] = int(r["config_value"])
            except (TypeError, ValueError):
                pass  # 异常值忽略，使用下方默认值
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


# ── 服务介绍 PDF ──────────────────────────────────────────────────────────
def get_service_pdf() -> Dict[str, Any]:
    """获取服务介绍 PDF 配置（url + title）"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT config_key, config_value FROM `site_config` "
                "WHERE config_key IN ('service_pdf_url', 'service_pdf_title')"
            )
            rows = cur.fetchall()
        result = {}
        for row in rows:
            if row["config_key"] == "service_pdf_url":
                result["url"] = row["config_value"]
            elif row["config_key"] == "service_pdf_title":
                result["title"] = row["config_value"]
        return result
    finally:
        conn.close()


def save_service_pdf(url: str, title: str = "") -> None:
    """保存服务介绍 PDF 配置"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            for key, val in [("service_pdf_url", url), ("service_pdf_title", title)]:
                cur.execute(
                    "INSERT INTO `site_config` (config_key, config_value) VALUES (%s, %s) "
                    "ON DUPLICATE KEY UPDATE config_value = VALUES(config_value)",
                    (key, val),
                )
        conn.commit()
    finally:
        conn.close()


def get_agreement_pdf() -> Dict[str, str]:
    """获取用户协议 PDF 配置（url + title）"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT config_key, config_value FROM `site_config` "
                "WHERE config_key IN ('agreement_pdf_url', 'agreement_pdf_title')"
            )
            rows = cur.fetchall()
        result = {}
        for row in rows:
            if row["config_key"] == "agreement_pdf_url":
                result["url"] = row["config_value"]
            elif row["config_key"] == "agreement_pdf_title":
                result["title"] = row["config_value"]
        return result
    finally:
        conn.close()


def save_agreement_pdf(url: str, title: str = "") -> None:
    """保存用户协议 PDF 配置"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            for key, val in [("agreement_pdf_url", url), ("agreement_pdf_title", title)]:
                cur.execute(
                    "INSERT INTO `site_config` (config_key, config_value) VALUES (%s, %s) "
                    "ON DUPLICATE KEY UPDATE config_value = VALUES(config_value)",
                    (key, val),
                )
        conn.commit()
    finally:
        conn.close()
