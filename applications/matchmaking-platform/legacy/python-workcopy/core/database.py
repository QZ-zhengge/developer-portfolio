"""
core/database.py - 数据库连接管理

提供：
- 异步连接池（aiomysql）：供 FastAPI 异步路由使用
- 同步连接（pymysql）：供管理脚本和管理端使用
- 初始化函数：建表 + 种子数据
"""
from __future__ import annotations

from typing import Optional, List, Dict, Any

import pymysql
import aiomysql
from pymysql.cursors import DictCursor as SyncDictCursor
from aiomysql.cursors import DictCursor as AsyncDictCursor

from core.config import (
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB,
)

# ── 建表 DDL（全部 IF NOT EXISTS，幂等可重复执行） ────────────────────────────
_DDL: List[str] = [
    # 1. 省份
    """CREATE TABLE IF NOT EXISTS provinces (
        id   INT         NOT NULL,
        name VARCHAR(50) NOT NULL,
        PRIMARY KEY (id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 2. 城市
    """CREATE TABLE IF NOT EXISTS cities (
        id          INT         NOT NULL,
        province_id INT         NOT NULL,
        name        VARCHAR(50) NOT NULL,
        PRIMARY KEY (id),
        KEY idx_province_id (province_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 3. 用户
    """CREATE TABLE IF NOT EXISTS users (
        id            INT          AUTO_INCREMENT PRIMARY KEY,
        username      VARCHAR(50)  NOT NULL,
        phone         VARCHAR(20)  DEFAULT NULL,
        password_hash VARCHAR(255) NOT NULL,
        openid        VARCHAR(100) DEFAULT NULL,
        unionid       VARCHAR(100) DEFAULT NULL,
        nickname      VARCHAR(100) DEFAULT NULL,
        avatar        VARCHAR(500) DEFAULT NULL,
        wechat_phone  VARCHAR(20)  DEFAULT NULL,
        created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        UNIQUE KEY uq_phone  (phone),
        UNIQUE KEY uq_openid (openid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 4. 验证码
    """CREATE TABLE IF NOT EXISTS verify_codes (
        id         INT         AUTO_INCREMENT PRIMARY KEY,
        phone      VARCHAR(20) NOT NULL,
        code       VARCHAR(10) NOT NULL,
        used       TINYINT(1)  DEFAULT 0,
        created_at TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
        KEY idx_phone (phone)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 5. 订单
    """CREATE TABLE IF NOT EXISTS orders (
        id           INT         AUTO_INCREMENT PRIMARY KEY,
        user_id      INT         NOT NULL,
        region       VARCHAR(50) DEFAULT NULL,
        city_id      INT         DEFAULT NULL,
        status       VARCHAR(20) DEFAULT 'pending',
        out_trade_no VARCHAR(64) DEFAULT NULL,
        paid_at      DATETIME    DEFAULT NULL,
        created_at   TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
        KEY idx_user_id (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 6. 真实顾问
    """CREATE TABLE IF NOT EXISTS agents (
        id         INT          AUTO_INCREMENT PRIMARY KEY,
        name       VARCHAR(50)  NOT NULL,
        city_id    INT          DEFAULT NULL,
        region     VARCHAR(100) DEFAULT NULL,
        wechat_qr  VARCHAR(500) DEFAULT NULL,
        wechat_id  VARCHAR(100) DEFAULT NULL,
        status     VARCHAR(20)  DEFAULT 'active',
        created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        KEY idx_city_id (city_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 7. 演示顾问（匹配动画用）
    """CREATE TABLE IF NOT EXISTS fake_agents (
        id         INT          AUTO_INCREMENT PRIMARY KEY,
        name       VARCHAR(50)  NOT NULL,
        avatar     VARCHAR(500) DEFAULT NULL,
        tag        VARCHAR(100) DEFAULT NULL,
        created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 8. 管理员
    """CREATE TABLE IF NOT EXISTS admins (
        id            INT          AUTO_INCREMENT PRIMARY KEY,
        username      VARCHAR(50)  NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at    TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 9. 站点配置
    """CREATE TABLE IF NOT EXISTS site_config (
        id           INT          AUTO_INCREMENT PRIMARY KEY,
        config_key   VARCHAR(100) NOT NULL UNIQUE,
        config_value VARCHAR(500) DEFAULT NULL,
        updated_at   TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 10. 登录统计
    """CREATE TABLE IF NOT EXISTS user_login_stats (
        id                  INT        AUTO_INCREMENT PRIMARY KEY,
        user_id             INT        NOT NULL,
        first_register_time DATETIME   DEFAULT NULL,
        login_time          DATETIME   DEFAULT CURRENT_TIMESTAMP,
        purchased_service   TINYINT(1) DEFAULT 0,
        payment_success     TINYINT(1) DEFAULT 0,
        KEY idx_user_id (user_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 11. 用户协议
    """CREATE TABLE IF NOT EXISTS agreement (
        id         INT       AUTO_INCREMENT PRIMARY KEY,
        title      VARCHAR(200) DEFAULT NULL,
        content    LONGTEXT     DEFAULT NULL,
        updated_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",
]

# ── 初始化种子数据 ────────────────────────────────────────────────────────────
_SEED_SQL: List[str] = [
    # 省份（32个省级行政区）
    """INSERT INTO provinces (id, name) VALUES
       (1,'北京'),(2,'天津'),(3,'河北'),(4,'山西'),(5,'内蒙古'),
       (6,'辽宁'),(7,'吉林'),(8,'黑龙江'),(9,'上海'),(10,'江苏'),
       (11,'浙江'),(12,'安徽'),(13,'福建'),(14,'江西'),(15,'山东'),
       (16,'河南'),(17,'湖北'),(18,'湖南'),(19,'广东'),(20,'广西'),
       (21,'海南'),(22,'重庆'),(23,'四川'),(24,'贵州'),(25,'云南'),
       (26,'西藏'),(27,'陕西'),(28,'甘肃'),(29,'青海'),(30,'宁夏'),
       (31,'新疆'),(32,'台湾')
       ON DUPLICATE KEY UPDATE name=VALUES(name)""",

    # 城市（仅北京和广东有城市数据，供演示用）
    """INSERT INTO cities (id, province_id, name) VALUES
       (1,1,'东城区'),(2,1,'西城区'),(3,1,'朝阳区'),(4,1,'丰台区'),
       (5,1,'石景山区'),(6,1,'海淀区'),(7,1,'通州区'),
       (100,19,'广州'),(101,19,'深圳'),(102,19,'珠海'),
       (103,19,'东莞'),(104,19,'佛山'),(105,19,'中山')
       ON DUPLICATE KEY UPDATE name=VALUES(name)""",

    # 站点配置初始值（在线人数）
    """INSERT INTO site_config (config_key, config_value) VALUES
       ('online_min','1000'),('online_max','5000'),('online_count','3000')
       ON DUPLICATE KEY UPDATE config_value=VALUES(config_value)""",
]


def _create_database_if_not_exists() -> None:
    """如果数据库不存在，先创建它（连接时不指定 database）"""
    conn = pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        charset="utf8mb4",
        cursorclass=SyncDictCursor,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DB}` "
                f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        print(f"[db] 数据库 `{MYSQL_DB}` 就绪（如需要则已创建）")
    finally:
        conn.close()


def _init_schema_sync() -> None:
    """同步建表 + 初始化种子数据（启动时执行一次）

    自动创建数据库（如不存在），然后建表并插入种子数据。
    全部使用 IF NOT EXISTS / ON DUPLICATE KEY UPDATE，幂等可重复执行。
    """
    # 1. 确保数据库存在
    _create_database_if_not_exists()

    # 2. 连接数据库，建表 + 种子数据
    conn = pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4",
        cursorclass=SyncDictCursor, autocommit=True,
    )
    try:
        with conn.cursor() as cur:
            for ddl in _DDL:
                cur.execute(ddl)
            for sql in _SEED_SQL:
                cur.execute(sql)
        print("[db] 表结构与基础数据初始化完成")
    finally:
        conn.close()


# ── 异步连接池 ────────────────────────────────────────────────────────────────
_pool: Optional[aiomysql.Pool] = None


async def init_pool() -> None:
    """初始化异步数据库连接池（应在 FastAPI 启动时调用）"""
    global _pool
    _init_schema_sync()  # 先同步建表，再建异步池
    _pool = await aiomysql.create_pool(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        db=MYSQL_DB, charset="utf8mb4",
        cursorclass=AsyncDictCursor, autocommit=True,
    )


def get_pool() -> aiomysql.Pool:
    """获取异步连接池（同步模式调用会抛 RuntimeError）"""
    if _pool is None:
        raise RuntimeError("数据库连接池未初始化，请先调用 init_pool()")
    return _pool


async def close_pool() -> None:
    """关闭异步连接池（应在 FastAPI 关闭时调用）"""
    global _pool
    if _pool:
        _pool.close()
        await _pool.wait_closed()
        _pool = None


# ── 同步连接（供脚本和管理端使用） ─────────────────────────────────────────────
def get_sync_conn() -> pymysql.Connection:
    """获取同步数据库连接（每次调用创建新连接，用完需 close()）"""
    return pymysql.connect(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        database=MYSQL_DB, charset="utf8mb4",
        cursorclass=SyncDictCursor,
    )
