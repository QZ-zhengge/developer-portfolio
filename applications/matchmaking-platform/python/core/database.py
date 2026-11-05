"""
core/database.py - 数据库连接管理

提供：
- 异步连接池（aiomysql）：供 FastAPI 异步路由使用
- 同步连接（pymysql）：供管理脚本和管理端使用
- 初始化函数：建表 + 种子数据
"""
from __future__ import annotations

import asyncio
import threading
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
        id   INT         NOT NULL AUTO_INCREMENT,
        name VARCHAR(50) NOT NULL,
        PRIMARY KEY (id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 2. 城市
    """CREATE TABLE IF NOT EXISTS cities (
        id          INT         NOT NULL AUTO_INCREMENT,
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
        photo      VARCHAR(500) DEFAULT NULL COMMENT '客服展示图片URL',
        status     VARCHAR(20)  DEFAULT 'active',
        created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        KEY idx_city_id (city_id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4""",

    # 7. 演示顾问（匹配动画用）
    """CREATE TABLE IF NOT EXISTS fake_agents (
        id          INT          AUTO_INCREMENT PRIMARY KEY,
        name        VARCHAR(50)  NOT NULL,
        avatar      VARCHAR(500) DEFAULT NULL,
        photo       VARCHAR(500) DEFAULT NULL COMMENT '假客服展示图片URL',
        tag         VARCHAR(100) DEFAULT NULL,
        status      VARCHAR(20)  DEFAULT 'active' COMMENT '状态: active/inactive',
        description VARCHAR(500) DEFAULT NULL COMMENT '假客服描述',
        created_at  TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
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

    # 12. 用户服务偏好
    """CREATE TABLE IF NOT EXISTS user_preferences (
        id                INT          AUTO_INCREMENT PRIMARY KEY,
        user_id           INT          NOT NULL,
        province_id       INT          NOT NULL,
        city_id           INT          NOT NULL,
        prefer_gender     VARCHAR(10)  DEFAULT NULL COMMENT '期望性别: male/female',
        prefer_age_range  VARCHAR(20)  DEFAULT NULL COMMENT '期望年龄区间: 18-23/24-28/29-33/33+',
        prefer_service    VARCHAR(20)  DEFAULT NULL COMMENT '线上/线下: online/offline',
        prefer_price      VARCHAR(20)  DEFAULT NULL COMMENT '期望价格区间: 50-80/80-120/120-150/150-200/200+',
        matched_agent_id  INT          DEFAULT NULL COMMENT '匹配到的服务人员ID(可为空)',
        created_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
        updated_at        TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        KEY idx_user_id (user_id),
        KEY idx_matched_agent (matched_agent_id)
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

# ── 字段迁移（为已有表追加新字段/索引，忽略已存在的错误） ───────────────────
_MIGRATIONS: List[str] = [
    # agents 表增加 photo 字段
    """ALTER TABLE agents ADD COLUMN photo VARCHAR(500) DEFAULT NULL COMMENT '客服展示图片URL'""",
    # fake_agents 表增加 photo 字段
    """ALTER TABLE fake_agents ADD COLUMN photo VARCHAR(500) DEFAULT NULL COMMENT '假客服展示图片URL'""",
    # fake_agents 表增加 status 字段（启用/禁用状态）
    """ALTER TABLE fake_agents ADD COLUMN status VARCHAR(20) DEFAULT 'active' COMMENT '状态: active/inactive'""",
    # fake_agents 表增加 description 字段（假客服描述）
    """ALTER TABLE fake_agents ADD COLUMN description VARCHAR(500) DEFAULT NULL COMMENT '假客服描述'""",
    # user_preferences 表添加 user_id 唯一约束（防止重复记录）
    """ALTER TABLE user_preferences ADD UNIQUE KEY uq_user_id (user_id)""",
    # site_config 表的 config_value 扩展为 TEXT（存储长 URL）
    """ALTER TABLE site_config MODIFY COLUMN config_value TEXT DEFAULT NULL""",
    # provinces 表 id 改为自增（兼容旧数据）
    """ALTER TABLE provinces MODIFY COLUMN id INT NOT NULL AUTO_INCREMENT""",
    # cities 表 id 改为自增（兼容旧数据）
    """ALTER TABLE cities MODIFY COLUMN id INT NOT NULL AUTO_INCREMENT""",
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
            # 执行字段迁移（忽略列/索引已存在的错误）
            for mig in _MIGRATIONS:
                try:
                    cur.execute(mig)
                except pymysql.err.OperationalError as e:
                    # 1060 = Duplicate column, 1061 = Duplicate key（已存在则跳过）
                    if e.args[0] not in (1060, 1061):
                        raise
        print("[db] 表结构与基础数据初始化完成")

        # 清理过期/已使用的验证码（防止表无限增长）
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM `verify_codes` WHERE `used` = 1 OR "
                "`created_at` < DATE_SUB(NOW(), INTERVAL 24 HOUR)"
            )
            cleaned = cur.rowcount
            if cleaned > 0:
                print(f"[db] 清理了 {cleaned} 条过期/已用验证码")
    finally:
        conn.close()


# ── 异步连接池 ────────────────────────────────────────────────────────────────
_pool: Optional[aiomysql.Pool] = None


async def init_pool() -> None:
    """初始化异步数据库连接池（应在 FastAPI 启动时调用）"""
    global _pool
    # 将同步建表操作放到线程池执行，避免阻塞事件循环
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, _init_schema_sync)
    _pool = await aiomysql.create_pool(
        host=MYSQL_HOST, port=MYSQL_PORT,
        user=MYSQL_USER, password=MYSQL_PASSWORD,
        db=MYSQL_DB, charset="utf8mb4",
        cursorclass=AsyncDictCursor, autocommit=True,
        minsize=1,            # 最小保持连接数
        maxsize=10,           # 最大连接数
        pool_recycle=1800,    # 30分钟回收连接（MySQL默认8小时超时）
        connect_timeout=10,   # 连接超时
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


# ── 同步连接池（供脚本和管理端使用） ─────────────────────────────────────
import threading

_sync_pool = None  # PooledDB 实例 或 False(降级模式) 或 None(未初始化)
_sync_lock = threading.Lock()


def _get_or_create_sync_pool():
    """获取或创建同步连接池（线程安全单例）"""
    global _sync_pool
    if _sync_pool is None:
        with _sync_lock:
            if _sync_pool is None:  # double-check locking
                try:
                    from dbutils.pooled_db import PooledDB

                    _sync_pool = PooledDB(
                        creator=pymysql,
                        maxconnections=10,
                        mincached=2,
                        maxcached=5,
                        maxshared=3,
                        blocking=True,
                        host=MYSQL_HOST,
                        port=MYSQL_PORT,
                        user=MYSQL_USER,
                        password=MYSQL_PASSWORD,
                        database=MYSQL_DB,
                        charset="utf8mb4",
                        cursorclass=SyncDictCursor,
                    )
                    print("[db] 同步连接池初始化完成 (PooledDB)")
                except ImportError:
                    # DBUtils 未安装时降级为单连接模式
                    _sync_pool = False  # 标记为未启用
                    print("[db] 警告: DBUtils 未安装，同步操作使用单连接模式")
    return _sync_pool


def get_sync_conn() -> pymysql.Connection:
    """获取同步数据库连接（优先使用连接池，无池则创建新连接）"""
    pool = _get_or_create_sync_pool()
    if isinstance(pool, bool) and not pool:
        # 降级模式：直接创建新连接
        return pymysql.connect(
            host=MYSQL_HOST, port=MYSQL_PORT,
            user=MYSQL_USER, password=MYSQL_PASSWORD,
            database=MYSQL_DB, charset="utf8mb4",
            cursorclass=SyncDictCursor,
        )
    # 连接池模式：从池中获取连接
    return pool.connection()
