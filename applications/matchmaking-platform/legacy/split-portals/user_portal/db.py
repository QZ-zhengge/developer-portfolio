"""
用户端数据库操作模块（异步版本）
"""
import pymysql
import aiomysql
from aiomysql.cursors import DictCursor
from typing import List, Dict, Any, Optional
import sys
import os

# 添加父目录到路径以导入 config
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# 全局连接池
pool: Optional[aiomysql.Pool] = None


async def init_db_pool():
    """初始化数据库连接池"""
    global pool
    pool = await aiomysql.create_pool(
        host=config.MYSQL_HOST,
        port=config.MYSQL_PORT,
        user=config.MYSQL_USER,
        password=config.MYSQL_PASSWORD,
        db=config.MYSQL_DB,
        charset='utf8mb4',
        cursorclass=DictCursor,
        autocommit=True
    )


async def close_db_pool():
    """关闭数据库连接池"""
    global pool
    if pool:
        pool.close()
        await pool.wait_closed()


def get_pool() -> aiomysql.Pool:
    """获取连接池"""
    global pool
    if pool is None:
        raise RuntimeError("数据库连接池未初始化，请先调用 init_db_pool()")
    return pool


# ---------- 用户相关 ----------
async def get_user_by_phone(phone: str) -> Optional[Dict]:
    """根据手机号获取用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `users` WHERE `phone` = %s", (phone,))
            return await cur.fetchone()


async def get_user_by_id(user_id: int) -> Optional[Dict]:
    """根据ID获取用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `users` WHERE `id` = %s", (user_id,))
            return await cur.fetchone()


async def get_user_by_openid(openid: str) -> Optional[Dict]:
    """根据openid获取用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `users` WHERE `openid` = %s", (openid,))
            return await cur.fetchone()


async def create_user(username: str, phone: str, password_hash: str) -> int:
    """创建用户"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "INSERT INTO `users` (`username`, `phone`, `password_hash`) VALUES (%s, %s, %s)",
                (username, phone, password_hash)
            )
            await conn.commit()
            return cur.lastrowid


# ---------- 验证码相关 ----------
async def create_verify_code(phone: str, code: str):
    """创建验证码"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            # 先删除旧验证码
            await cur.execute("DELETE FROM `verify_codes` WHERE `phone` = %s", (phone,))
            # 添加新验证码
            await cur.execute(
                "INSERT INTO `verify_codes` (`phone`, `code`) VALUES (%s, %s)",
                (phone, code)
            )
            await conn.commit()


async def consume_verify_code(phone: str, code: str) -> bool:
    """验证并消费验证码（验证后删除）"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM `verify_codes` WHERE `phone` = %s AND `code` = %s AND `used` = 0",
                (phone, code)
            )
            record = await cur.fetchone()
            if record:
                await cur.execute(
                    "UPDATE `verify_codes` SET `used` = 1 WHERE `id` = %s",
                    (record['id'],)
                )
                await conn.commit()
                return True
            return False


# ---------- 省份城市相关 ----------
async def get_all_provinces() -> List[Dict]:
    """获取所有省份"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `provinces` ORDER BY id")
            return await cur.fetchall()


async def get_cities_by_province(province_id: int) -> List[Dict]:
    """获取省份下的城市"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM `cities` WHERE `province_id` = %s ORDER BY id",
                (province_id,)
            )
            return await cur.fetchall()


async def get_available_cities() -> List[Dict]:
    """获取有客服的城市"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("""
                SELECT DISTINCT c.id, c.name, c.province_id, p.name as province_name
                FROM cities c
                LEFT JOIN provinces p ON c.province_id = p.id
                INNER JOIN agents a ON a.city_id = c.id AND a.status = 'active'
                ORDER BY p.name, c.name
            """)
            return await cur.fetchall()


async def get_province_by_id(province_id: int) -> Optional[Dict]:
    """根据ID获取省份"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `provinces` WHERE `id` = %s", (province_id,))
            return await cur.fetchone()


async def get_city_by_id(city_id: int) -> Optional[Dict]:
    """根据ID获取城市"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `cities` WHERE `id` = %s", (city_id,))
            return await cur.fetchone()


# ---------- 订单相关 ----------
async def create_order(user_id: int, region: str, city_id: int) -> int:
    """创建订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "INSERT INTO `orders` (`user_id`, `region`, `city_id`, `status`) VALUES (%s, %s, %s, 'pending')",
                (user_id, region, city_id)
            )
            await conn.commit()
            return cur.lastrowid


async def get_order_by_id(order_id: int) -> Optional[Dict]:
    """根据ID获取订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM `orders` WHERE `id` = %s", (order_id,))
            return await cur.fetchone()


async def update_order_paid(order_id: int):
    """更新订单为已支付"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "UPDATE `orders` SET `status` = 'paid' WHERE `id` = %s",
                (order_id,)
            )
            await conn.commit()


async def update_order_matched(order_id: int):
    """更新订单为已匹配"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "UPDATE `orders` SET `status` = 'matched' WHERE `id` = %s",
                (order_id,)
            )
            await conn.commit()


async def get_user_orders(user_id: int) -> List[Dict]:
    """获取用户的所有订单"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM `orders` WHERE `user_id` = %s ORDER BY id DESC",
                (user_id,)
            )
            return await cur.fetchall()


# ---------- 客服相关 ----------
async def get_agent_by_city(city_id: int) -> Optional[Dict]:
    """根据城市ID获取可用客服"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT * FROM `agents` WHERE `city_id` = %s AND `status` = 'active' LIMIT 1",
                (city_id,)
            )
            return await cur.fetchone()


async def get_random_fake_agents(count: int = 1) -> List[Dict]:
    """随机获取假客服"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                f"SELECT * FROM `fake_agents` ORDER BY RAND() LIMIT {count}"
            )
            return await cur.fetchall()


# ---------- 网站配置相关 ----------
async def get_site_config(key: str) -> Optional[str]:
    """获取网站配置值"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT config_value FROM `site_config` WHERE `config_key` = %s",
                (key,)
            )
            result = await cur.fetchone()
            return result['config_value'] if result else None


async def update_site_config(key: str, value: str) -> bool:
    """更新网站配置值"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "UPDATE `site_config` SET `config_value` = %s WHERE `config_key` = %s",
                (value, key)
            )
            await conn.commit()
            return cur.rowcount > 0


async def get_online_count() -> Dict[str, int]:
    """获取在线人数配置和当前值"""
    async with get_pool().acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT config_key, config_value FROM `site_config` WHERE config_key IN ('online_min', 'online_max', 'online_count')")
            results = await cur.fetchall()
            config = {r['config_key']: int(r['config_value']) for r in results}
            return {
                'min': config.get('online_min', 1000),
                'max': config.get('online_max', 5000),
                'count': config.get('online_count', 3000)
            }