"""
apps/user_app/service.py - 用户端业务逻辑层

所有用户端业务逻辑集中在此，与路由层（router.py）分离。
直接操作数据库，返回加工后的业务数据。
"""
from __future__ import annotations

import random
import secrets
from datetime import datetime, timedelta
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


async def get_latest_code_time(phone: str) -> Optional[datetime]:
    """获取指定手机号最近一次验证码发送时间（用于频率限制）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT `created_at` FROM `verify_codes` WHERE `phone` = %s ORDER BY id DESC LIMIT 1",
                (phone,),
            )
            row = await cur.fetchone()
            if row and row["created_at"]:
                return row["created_at"]
            return None


async def consume_verify_code(phone: str, code: str, ttl_minutes: int = 5) -> bool:
    """原子性验证并消费验证码（防并发竞态 + 过期检查）

    使用单条 UPDATE 原子操作：同时校验 phone/code/未使用/未过期，
    成功时标记为已使用并返回 True。
    """
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""
                UPDATE `verify_codes` SET `used` = 1
                WHERE `phone` = %s AND `code` = %s AND `used` = 0
                  AND `created_at` > DATE_SUB(NOW(), INTERVAL %s MINUTE)
            """, (phone, code, ttl_minutes))
            return cur.rowcount > 0


# ── 用户 ─────────────────────────────────────────────────────────────────────
async def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """根据ID获取用户（排除敏感字段）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id, username, phone, openid, unionid, nickname, "
                "avatar, wechat_phone, created_at "
                "FROM `users` WHERE `id` = %s",
                (user_id,),
            )
            return await cur.fetchone()


async def get_user_by_phone(phone: str) -> Optional[Dict[str, Any]]:
    """根据手机号获取用户（排除敏感字段）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id, username, phone, openid, unionid, nickname, "
                "avatar, wechat_phone, created_at "
                "FROM `users` WHERE `phone` = %s",
                (phone,),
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
    count = max(1, min(count, 10))  # 安全边界
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `fake_agents` ORDER BY RAND() LIMIT %s",
                (count,),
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
    """记录用户登录（UPSERT：同一用户只保留一条记录，更新登录时间）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            if is_new:
                # 新用户：首次注册
                await cur.execute(
                    """INSERT INTO `user_login_stats`
                       (`user_id`, `first_register_time`, `login_time`)
                       VALUES (%s, %s, NOW())
                       ON DUPLICATE KEY UPDATE
                         `login_time` = NOW(),
                         `first_register_time` = COALESCE(`first_register_time`, VALUES(`first_register_time`))
                    """,
                    (user_id, datetime.now()),
                )
            else:
                # 老用户：仅更新登录时间（如果记录不存在则创建）
                await cur.execute(
                    """INSERT INTO `user_login_stats`
                       (`user_id`, `login_time`)
                       VALUES (%s, NOW())
                       ON DUPLICATE KEY UPDATE `login_time` = NOW()
                    """,
                    (user_id,),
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


# ── 微信登录 ─────────────────────────────────────────────────────────────────
async def get_user_by_openid(openid: str) -> Optional[Dict[str, Any]]:
    """根据 openid 获取用户（排除敏感字段）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id, username, phone, openid, unionid, nickname, "
                "avatar, wechat_phone, created_at "
                "FROM `users` WHERE `openid` = %s",
                (openid,),
            )
            return await cur.fetchone()


async def get_or_create_wechat_user(openid: str, phone: Optional[str] = None,
                                   nickname: Optional[str] = None,
                                   avatar: Optional[str] = None) -> tuple[Dict[str, Any], bool]:
    """
    根据 openid 获取或创建微信用户。
    如果用户存在则返回；不存在则创建新用户。
    返回 (user, is_new)
    """
    user = await get_user_by_openid(openid)
    is_new = False

    if user:
        # 更新手机号（如有新）
        if phone and not user.get("phone"):
            async with get_pool().acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "UPDATE `users` SET `phone` = %s WHERE `id` = %s",
                        (phone, user["id"]),
                    )
            user = await get_user_by_id(user["id"])
        return user, False

    # 创建新用户
    if phone:
        # 优先用手机号查找是否已存在
        existing = await get_user_by_phone(phone)
        if existing:
            # 已有用手机号注册的用户，绑定 openid
            async with get_pool().acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute(
                        "UPDATE `users` SET `openid` = %s, `nickname` = %s, `avatar` = %s WHERE `id` = %s",
                        (openid, nickname, avatar, existing["id"]),
                    )
            user = await get_user_by_id(existing["id"])
            return user, False

        username = f"用户{phone[-4:]}"
    else:
        username = f"微信用户{openid[-6:]}"

    password_hash = hash_password(f"wechat_{openid}_default")
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO `users` (`username`, `phone`, `openid`, `nickname`, `avatar`, `password_hash`) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (username, phone, openid, nickname, avatar, password_hash),
            )
            user_id = cur.lastrowid

    user = await get_user_by_id(user_id)
    is_new = True
    await record_login(user["id"], is_new=True)
    return user, is_new


async def wechat_login(phone: Optional[str] = None,
                       openid: Optional[str] = None,
                       nickname: Optional[str] = None,
                       avatar: Optional[str] = None) -> tuple[str, str]:
    """
    微信登录（手机号或openid授权方式）。
    返回 (access_token, username)
    - 如传入 phone：使用手机号创建/查找用户
    - 如传入 openid：使用 openid 创建/查找用户
    """
    if phone:
        user, is_new = await get_or_create_wechat_user(
            openid=openid or f"phone_{phone}",
            phone=phone,
            nickname=nickname,
            avatar=avatar,
        )
    elif openid:
        user, is_new = await get_or_create_wechat_user(
            openid=openid,
            nickname=nickname,
            avatar=avatar,
        )
    else:
        raise ValueError("必须提供 phone 或 openid")

    token = create_user_token(user["id"], user["username"])
    return token, user["username"]


# ── 用户偏好 ─────────────────────────────────────────────────────────────────
async def save_user_preferences(
    user_id: int,
    province_id: int,
    city_id: int,
    prefer_gender: str,
    prefer_age_range: str,
    prefer_service: str,
    prefer_price: str,
) -> int:
    """保存用户服务偏好（UPSERT：同一用户只保留最新一条偏好记录）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                """INSERT INTO `user_preferences`
                   (`user_id`, `province_id`, `city_id`, `prefer_gender`,
                    `prefer_age_range`, `prefer_service`, `prefer_price`)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)
                   ON DUPLICATE KEY UPDATE
                     `province_id` = VALUES(`province_id`),
                     `city_id` = VALUES(`city_id`),
                     `prefer_gender` = VALUES(`prefer_gender`),
                     `prefer_age_range` = VALUES(`prefer_age_range`),
                     `prefer_service` = VALUES(`prefer_service`),
                     `prefer_price` = VALUES(`prefer_price`)
                """,
                (user_id, province_id, city_id, prefer_gender,
                 prefer_age_range, prefer_service, prefer_price),
            )
            # 返回受影响行的 ID（UPSERT 时 lastrowid 不准确，用 user_id 查询）
            if cur.lastrowid:
                return cur.lastrowid
            # 已存在记录时返回其 id
            await cur.execute(
                "SELECT `id` FROM `user_preferences` WHERE `user_id` = %s LIMIT 1",
                (user_id,),
            )
            row = await cur.fetchone()
            return row["id"] if row else 0


async def get_user_latest_preferences(user_id: int) -> Optional[Dict[str, Any]]:
    """获取用户最近一次偏好记录"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT * FROM `user_preferences` WHERE `user_id` = %s "
                "ORDER BY id DESC LIMIT 1",
                (user_id,),
            )
            return await cur.fetchone()


async def update_preference_matched_agent(pref_id: int, agent_id: int) -> None:
    """更新偏好记录中匹配到的服务人员ID"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "UPDATE `user_preferences` SET `matched_agent_id` = %s WHERE `id` = %s",
                (agent_id, pref_id),
            )
