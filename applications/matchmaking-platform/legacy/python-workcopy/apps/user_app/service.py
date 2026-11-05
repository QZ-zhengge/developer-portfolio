"""
apps/user_app/service.py - 用户端业务逻辑层

所有用户端业务逻辑集中在此，与路由层（router.py）分离。
直接操作数据库，返回加工后的业务数据。
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import Optional, List, Dict, Any

import aiomysql

from core import (
    get_pool, get_sync_conn, hash_password, create_user_token,
    send_verify_code, AppException, InvalidTokenException,
)
from core.database import get_pool as _get_pool


# ── 验证码 ─────────────────────────────────────────────────────────────────────
async def create_verify_code(phone: str, code: str) -> None:
    """创建验证码（写入数据库）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "DELETE FROM `verify_codes` WHERE `phone` = %s",
                (phone,),
            )
            await cur.execute(
                "INSERT INTO `verify_codes` (`phone`, `code`) VALUES (%s, %s)",
                (phone, code),
            )


async def consume_verify_code(phone: str, code: str) -> bool:
    """验证并消费验证码（验证后删除，返回是否成功）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `verify_codes` WHERE `phone` = %s AND `code` = %s AND `used` = 0",
                (phone, code),
            )
            record = await cur.fetchone()
            if not record:
                return False
            await cur.execute(
                "UPDATE `verify_codes` SET `used` = 1 WHERE `id` = %s",
                (record["id"],),
            )
            return True


# ── 用户 ─────────────────────────────────────────────────────────────────────
async def get_user_by_phone(phone: str) -> Optional[Dict[str, Any]]:
    """根据手机号获取用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `users` WHERE `phone` = %s",
                (phone,),
            )
            return await cur.fetchone()


async def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `users` WHERE `id` = %s",
                (user_id,),
            )
            return await cur.fetchone()


async def create_user(username: str, phone: str) -> int:
    """创建用户（自动生成默认密码哈希）"""
    password_hash = hash_password(f"phone_{phone}_default")
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO `users` (`username`, `phone`, `password_hash`) VALUES (%s, %s, %s)",
                (username, phone, password_hash),
            )
            return cur.lastrowid


# ── 省份/城市 ────────────────────────────────────────────────────────────────
async def get_all_provinces() -> List[Dict[str, Any]]:
    """获取所有省份"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT * FROM `provinces` ORDER BY id")
            return await cur.fetchall()


async def get_cities_by_province(province_id: int) -> List[Dict[str, Any]]:
    """获取省份下的城市"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
                (province_id,),
            )
            return await cur.fetchall()


async def get_available_cities() -> List[Dict[str, Any]]:
    """获取有客服的城市"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""
                SELECT DISTINCT c.id, c.name, c.province_id, p.name as province_name
                FROM cities c
                LEFT JOIN provinces p ON c.province_id = p.id
                INNER JOIN agents a ON a.city_id = c.id AND a.status = 'active'
                ORDER BY p.name, c.name
            """)
            return await cur.fetchall()


# ── 订单 ────────────────────────────────────────────────────────────────────────
async def create_order(user_id: int, region: str, city_id: Optional[int]) -> int:
    """创建订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO `orders` (`user_id`, `region`, `city_id`, `status`) VALUES (%s, %s, %s, 'pending')",
                (user_id, region, city_id),
            )
            return cur.lastrowid


async def get_order_by_id(order_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `orders` WHERE `id` = %s",
                (order_id,),
            )
            return await cur.fetchone()


async def update_order_paid(order_id: int) -> None:
    """更新订单为已支付"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE `orders` SET `status` = 'paid' WHERE `id` = %s",
                (order_id,),
            )


async def get_user_orders(user_id: int) -> List[Dict[str, Any]]:
    """获取用户的所有订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `orders` WHERE `user_id` = %s ORDER BY id DESC",
                (user_id,),
            )
            return await cur.fetchall()


# ── 匹配 ──────────────────────────────────────────────────────────────────────────
async def get_random_fake_agents(count: int = 1) -> List[Dict[str, Any]]:
    """随机获取假客服"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                f"SELECT * FROM `fake_agents` ORDER BY RAND() LIMIT {count}"
            )
            return await cur.fetchall()


async def get_agent_by_city(city_id: int) -> Optional[Dict[str, Any]]:
    """根据城市ID获取可用客服"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `agents` WHERE `city_id` = %s AND `status` = 'active' LIMIT 1",
                (city_id,),
            )
            return await cur.fetchone()


# ── 在线人数 ──────────────────────────────────────────────────────────────────────
async def get_online_config() -> Dict[str, int]:
    """获取在线人数配置"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT config_key, config_value FROM `site_config` "
                "WHERE config_key IN ('online_min','online_max','online_count')"
            )
            cfg = {r["config_key"]: int(r["config_value"]) for r in await cur.fetchall()}
            return {
                "min": cfg.get("online_min", 1000),
                "max": cfg.get("online_max", 5000),
                "count": cfg.get("online_count", 3000),
            }


async def update_site_config(key: str, value: str) -> None:
    """更新站点配置"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE `site_config` SET `config_value` = %s WHERE `config_key` = %s",
                (value, key),
            )


# ── 登录统计 ─────────────────────────────────────────────────────────────────
async def record_login(user_id: int, is_new: bool) -> None:
    """记录用户登录"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO `user_login_stats` (`user_id`, `first_register_time`) VALUES (%s, %s)",
                (user_id, datetime.now() if is_new else None),
            )


# ── 协议 ─────────────────────────────────────────────────────────────────────────
def get_agreement() -> Dict[str, Any]:
    """获取用户协议内容（同步）"""
    conn = get_sync_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT content, updated_at FROM agreement ORDER BY id DESC LIMIT 1"
            )
            row = cur.fetchone()
        if row:
            return {
                "content": row["content"] or "",
                "updated_at": row["updated_at"].isoformat() if row["updated_at"] else None,
            }
        return {"content": "", "updated_at": None}
    finally:
        conn.close()
