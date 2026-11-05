-- ============================================================
-- 动融配对平台 - 完整建表脚本
-- 数据库: match_db
-- 字符集: utf8mb4
-- 用法:
--   mysql -u root -p < schema.sql
--   或在 MySQL 客户端执行: SOURCE /path/to/schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS match_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE match_db;

-- ──────────────────────────────────────────────────────────
-- 1. 省份表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS provinces (
    id   INT          NOT NULL,
    name VARCHAR(50)  NOT NULL,
    PRIMARY KEY (id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='省份表';


-- ──────────────────────────────────────────────────────────
-- 2. 城市/区县表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS cities (
    id          INT         NOT NULL,
    province_id INT         NOT NULL COMMENT '所属省份 id',
    name        VARCHAR(50) NOT NULL,
    PRIMARY KEY (id),
    KEY idx_province_id (province_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='城市/区县表';


-- ──────────────────────────────────────────────────────────
-- 3. 用户表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id            INT           AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)   NOT NULL                    COMMENT '用户名',
    phone         VARCHAR(20)   DEFAULT NULL                COMMENT '手机号',
    password_hash VARCHAR(255)  NOT NULL                    COMMENT '密码哈希',
    openid        VARCHAR(100)  DEFAULT NULL                COMMENT '微信 openid（保留字段）',
    unionid       VARCHAR(100)  DEFAULT NULL                COMMENT '微信 unionid（保留字段）',
    nickname      VARCHAR(100)  DEFAULT NULL                COMMENT '微信昵称（保留字段）',
    avatar        VARCHAR(500)  DEFAULT NULL                COMMENT '微信头像（保留字段）',
    wechat_phone  VARCHAR(20)   DEFAULT NULL                COMMENT '微信绑定手机（保留字段）',
    created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_phone   (phone),
    UNIQUE KEY uq_openid  (openid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';


-- ──────────────────────────────────────────────────────────
-- 4. 验证码表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS verify_codes (
    id         INT          AUTO_INCREMENT PRIMARY KEY,
    phone      VARCHAR(20)  NOT NULL              COMMENT '手机号',
    code       VARCHAR(10)  NOT NULL              COMMENT '验证码',
    used       TINYINT(1)   DEFAULT 0             COMMENT '是否已使用 0否1是',
    created_at TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
    KEY idx_phone (phone)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='短信验证码表';


-- ──────────────────────────────────────────────────────────
-- 5. 订单表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    id           INT           AUTO_INCREMENT PRIMARY KEY,
    user_id      INT           NOT NULL                          COMMENT '用户 id',
    region       VARCHAR(50)   DEFAULT NULL                      COMMENT '选择的省份名称',
    city_id      INT           DEFAULT NULL                      COMMENT '城市 id',
    status       VARCHAR(20)   DEFAULT 'pending'                 COMMENT '订单状态: pending/matched',
    out_trade_no VARCHAR(64)   DEFAULT NULL                      COMMENT '支付订单号（保留字段）',
    paid_at      DATETIME      DEFAULT NULL                      COMMENT '支付时间（保留字段）',
    created_at   TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    KEY idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='订单表';


-- ──────────────────────────────────────────────────────────
-- 6. 真实经纪人/顾问表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agents (
    id         INT           AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(50)   NOT NULL                   COMMENT '顾问姓名',
    city_id    INT           DEFAULT NULL               COMMENT '所属城市 id',
    region     VARCHAR(100)  DEFAULT NULL               COMMENT '所属地区描述',
    wechat_qr  VARCHAR(500)  DEFAULT NULL               COMMENT '客服二维码图片路径',
    status     VARCHAR(20)   DEFAULT 'active'           COMMENT '状态: active/inactive',
    created_at TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    KEY idx_city_id (city_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='真实顾问表';


-- ──────────────────────────────────────────────────────────
-- 7. 虚假/演示经纪人表（匹配前两步展示用）
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fake_agents (
    id         INT           AUTO_INCREMENT PRIMARY KEY,
    name       VARCHAR(50)   NOT NULL    COMMENT '显示姓名',
    avatar     VARCHAR(500)  DEFAULT NULL COMMENT '头像路径',
    tag        VARCHAR(100)  DEFAULT NULL COMMENT '标签描述',
    created_at TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='演示顾问表（匹配动画用）';


-- ──────────────────────────────────────────────────────────
-- 8. 管理员表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admins (
    id            INT           AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)   NOT NULL UNIQUE  COMMENT '管理员用户名',
    password_hash VARCHAR(255)  NOT NULL          COMMENT '密码哈希',
    created_at    TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='管理员表';


-- ──────────────────────────────────────────────────────────
-- 9. 站点配置表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS site_config (
    id           INT           AUTO_INCREMENT PRIMARY KEY,
    config_key   VARCHAR(100)  NOT NULL UNIQUE  COMMENT '配置键',
    config_value VARCHAR(500)  DEFAULT NULL     COMMENT '配置值',
    updated_at   TIMESTAMP     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='站点配置表';


-- ──────────────────────────────────────────────────────────
-- 10. 用户登录统计表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS user_login_stats (
    id                  INT       AUTO_INCREMENT PRIMARY KEY,
    user_id             INT       NOT NULL               COMMENT '用户 id',
    first_register_time DATETIME  DEFAULT NULL           COMMENT '首次注册时间',
    login_time          DATETIME  DEFAULT CURRENT_TIMESTAMP COMMENT '本次登录时间',
    purchased_service   TINYINT(1) DEFAULT 0             COMMENT '是否购买服务 0否1是',
    payment_success     TINYINT(1) DEFAULT 0             COMMENT '是否付款成功 0否1是（保留字段）',
    KEY idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户登录统计表';


-- ──────────────────────────────────────────────────────────
-- 11. 用户协议表
-- ──────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS agreement (
    id         INT            AUTO_INCREMENT PRIMARY KEY,
    title      VARCHAR(200)   DEFAULT NULL   COMMENT '协议标题',
    content    LONGTEXT       DEFAULT NULL   COMMENT '协议正文（支持富文本/Markdown）',
    updated_at TIMESTAMP      DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户协议表';


-- ============================================================
-- 初始化基础数据
-- ============================================================

-- ── 省份数据 ───────────────────────────────────────────────

-- ── 城市/区县数据（北京、广东） ────────────────────────────

-- ── 站点配置初始值 ─────────────────────────────────────────
