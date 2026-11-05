-- ============================================================
-- 健步行微信小程序 - MySQL 数据库初始化脚本
-- 运行方式: mysql -u root -p < init.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS `wechat_step`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `wechat_step`;

-- 用户表
CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  openid VARCHAR(128) UNIQUE NOT NULL COMMENT '微信openid',
  nickname VARCHAR(64) DEFAULT '' COMMENT '昵称',
  avatar VARCHAR(512) DEFAULT '' COMMENT '头像URL',
  phone VARCHAR(20) DEFAULT '' COMMENT '手机号',
  emp_no VARCHAR(32) DEFAULT '' COMMENT '工号',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_openid (openid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- 活动表
CREATE TABLE IF NOT EXISTS activities (
  id INT AUTO_INCREMENT PRIMARY KEY,
  title VARCHAR(128) NOT NULL COMMENT '活动标题',
  description TEXT COMMENT '活动描述',
  type ENUM('normal','map') DEFAULT 'normal' COMMENT '类型：normal普通 | map地图打卡',
  start_date DATE NOT NULL COMMENT '开始日期',
  end_date DATE NOT NULL COMMENT '结束日期',
  reg_start_date DATE NOT NULL COMMENT '报名开始日期',
  reg_end_date DATE NOT NULL COMMENT '报名截止日期',
  allow_group TINYINT(1) DEFAULT 0 COMMENT '是否允许分组',
  groups_json TEXT COMMENT '分组列表JSON数组',
  checkpoints_json TEXT COMMENT '打卡点JSON数组',
  require_name TINYINT(1) DEFAULT 0 COMMENT '是否要求填写姓名',
  require_phone TINYINT(1) DEFAULT 0 COMMENT '是否要求填写手机',
  require_email TINYINT(1) DEFAULT 0 COMMENT '是否要求填写邮箱',
  require_emp_no TINYINT(1) DEFAULT 0 COMMENT '是否要求填写工号',
  require_note TINYINT(1) DEFAULT 0 COMMENT '是否要求填写备注',
  creator_openid VARCHAR(128) NOT NULL COMMENT '创建者openid',
  creator_name VARCHAR(64) DEFAULT '' COMMENT '创建者姓名',
  status ENUM('draft','active','ended') DEFAULT 'active' COMMENT '状态',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_creator (creator_openid),
  INDEX idx_status (status),
  INDEX idx_dates (start_date, end_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='活动表';

-- 活动成员表
CREATE TABLE IF NOT EXISTS members (
  id INT AUTO_INCREMENT PRIMARY KEY,
  activity_id INT NOT NULL COMMENT '活动ID',
  user_id INT DEFAULT NULL COMMENT '用户ID（可为null表示匿名）',
  openid VARCHAR(128) NOT NULL COMMENT '微信openid',
  name VARCHAR(64) NOT NULL COMMENT '报名姓名',
  phone VARCHAR(20) DEFAULT '' COMMENT '手机号',
  email VARCHAR(128) DEFAULT '' COMMENT '邮箱',
  emp_no VARCHAR(32) DEFAULT '' COMMENT '工号',
  note TEXT COMMENT '备注',
  group_name VARCHAR(64) DEFAULT '' COMMENT '所属分组',
  joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_activity_openid (activity_id, openid),
  INDEX idx_activity (activity_id),
  INDEX idx_openid (openid),
  FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='活动成员表';

-- 步数记录表
CREATE TABLE IF NOT EXISTS step_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL COMMENT '用户ID',
  activity_id INT DEFAULT NULL COMMENT '活动ID（可为空表示个人）',
  openid VARCHAR(128) NOT NULL COMMENT 'openid',
  record_date DATE NOT NULL COMMENT '记录日期',
  step_count INT NOT NULL DEFAULT 0 COMMENT '步数',
  km DECIMAL(8,3) DEFAULT 0.000 COMMENT '公里数',
  source ENUM('werun','manual','sync') DEFAULT 'werun' COMMENT '数据来源',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_user_activity_date (user_id, activity_id, record_date),
  INDEX idx_openid_date (openid, record_date),
  INDEX idx_activity_date (activity_id, record_date),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='步数记录表';

-- 打卡记录表
CREATE TABLE IF NOT EXISTS checkins (
  id INT AUTO_INCREMENT PRIMARY KEY,
  activity_id INT NOT NULL COMMENT '活动ID',
  user_id INT NOT NULL COMMENT '用户ID',
  openid VARCHAR(128) NOT NULL COMMENT 'openid',
  checkpoint_id INT NOT NULL COMMENT '打卡点ID',
  checkpoint_name VARCHAR(128) NOT NULL COMMENT '打卡点名称',
  latitude DECIMAL(10,7) NOT NULL COMMENT '纬度',
  longitude DECIMAL(11,7) NOT NULL COMMENT '经度',
  total_km DECIMAL(8,3) DEFAULT 0 COMMENT '打卡时累计公里',
  checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uk_user_checkpoint (user_id, activity_id, checkpoint_id),
  INDEX idx_activity (activity_id),
  INDEX idx_openid (openid),
  FOREIGN KEY (activity_id) REFERENCES activities(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='打卡记录表';

-- ============================================================
-- 演示数据（可选，正式上线前可删除）
-- ============================================================
-- 活动示例


SELECT '✅ 数据库初始化完成！' AS status;
