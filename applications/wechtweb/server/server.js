/**
 * 健步行微信小程序 - 后端服务
 * Node.js + Express + MySQL
 */
const express = require('express')
const mysql = require('mysql2/promise')
const cors = require('cors')
const bodyParser = require('body-parser')
const axios = require('axios')
const jwt = require('jsonwebtoken')
require('dotenv').config()

const app = express()
const PORT = process.env.PORT || 3000

// ============ 中间件 ============
app.use(cors())
app.use(bodyParser.json({ limit: '10mb' }))
app.use(bodyParser.urlencoded({ extended: true }))

// 静态文件
app.use('/uploads', express.static('uploads'))

// ============ MySQL 连接池 ============
const pool = mysql.createPool({
  host: process.env.DB_HOST || 'localhost',
  port: process.env.DB_PORT || 3306,
  user: process.env.DB_USER || 'root',
  password: process.env.DB_PASSWORD || '',
  database: process.env.DB_NAME || 'wechat_step',
  waitForConnections: true,
  connectionLimit: 20,
  queueLimit: 0,
  charset: 'utf8mb4'
})

// ============ 初始化数据库表 ============
async function initDatabase() {
  const connection = await pool.getConnection()
  try {
    await connection.query(`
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
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表'
    `)

    await connection.query(`
      CREATE TABLE IF NOT EXISTS activities (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(128) NOT NULL COMMENT '活动标题',
        description TEXT COMMENT '活动描述',
        type ENUM('normal','map') DEFAULT 'normal' COMMENT '类型',
        start_date DATE NOT NULL COMMENT '开始日期',
        end_date DATE NOT NULL COMMENT '结束日期',
        reg_start_date DATE NOT NULL COMMENT '报名开始',
        reg_end_date DATE NOT NULL COMMENT '报名截止',
        allow_group TINYINT(1) DEFAULT 0 COMMENT '是否允许分组',
        groups_json TEXT COMMENT '分组列表JSON',
        checkpoints_json TEXT COMMENT '打卡点JSON',
        require_name TINYINT(1) DEFAULT 0 COMMENT '是否需要姓名',
        require_phone TINYINT(1) DEFAULT 0 COMMENT '是否需要手机',
        require_email TINYINT(1) DEFAULT 0 COMMENT '是否需要邮箱',
        require_emp_no TINYINT(1) DEFAULT 0 COMMENT '是否需要工号',
        require_note TINYINT(1) DEFAULT 0 COMMENT '是否需要备注',
        creator_openid VARCHAR(128) NOT NULL COMMENT '创建者openid',
        creator_name VARCHAR(64) DEFAULT '' COMMENT '创建者姓名',
        status ENUM('draft','active','ended') DEFAULT 'active' COMMENT '状态',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_creator (creator_openid),
        INDEX idx_status (status),
        INDEX idx_dates (start_date, end_date)
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='活动表'
    `)

    await connection.query(`
      CREATE TABLE IF NOT EXISTS members (
        id INT AUTO_INCREMENT PRIMARY KEY,
        activity_id INT NOT NULL COMMENT '活动ID',
        user_id INT DEFAULT NULL COMMENT '用户ID(可为null表示匿名)',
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
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='活动成员表'
    `)

    await connection.query(`
      CREATE TABLE IF NOT EXISTS step_records (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL COMMENT '用户ID',
        activity_id INT DEFAULT NULL COMMENT '活动ID(可为空表示个人)',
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
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='步数记录表'
    `)

    await connection.query(`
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
      ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='打卡记录表'
    `)

    console.log('✅ 数据库表初始化完成')
  } catch (err) {
    console.error('❌ 数据库初始化失败:', err.message)
    throw err
  } finally {
    connection.release()
  }
}

// ============ JWT 中间件 ============
const JWT_SECRET = process.env.JWT_SECRET || 'wechat-step-secret-2024'

function generateToken(openid) {
  return jwt.sign({ openid }, JWT_SECRET, { expiresIn: '30d' })
}

function verifyToken(req, res, next) {
  const token = req.headers.authorization?.replace('Bearer ', '')
  if (!token) {
    return res.status(401).json({ code: 401, message: '未登录' })
  }
  try {
    const decoded = jwt.verify(token, JWT_SECRET)
    req.openid = decoded.openid
    next()
  } catch (e) {
    return res.status(401).json({ code: 401, message: '登录已过期' })
  }
}

// ============ 微信接口 ============
const WECHAT_APPID = process.env.WECHAT_APPID || ''
const WECHAT_SECRET = process.env.WECHAT_SECRET || ''

// 微信登录
app.post('/api/wechat/login', async (req, res) => {
  try {
    const { code } = req.body
    if (!code) {
      return res.status(400).json({ code: 400, message: 'code不能为空' })
    }

    // 调用微信 code2session
    const url = `https://api.weixin.qq.com/sns/jscode2session?appid=${WECHAT_APPID}&secret=${WECHAT_SECRET}&js_code=${code}&grant_type=authorization_code`
    const wxRes = await axios.get(url)
    const wxData = wxRes.data

    if (wxData.errcode) {
      return res.status(400).json({ code: wxData.errcode, message: wxData.errmsg || '微信登录失败' })
    }

    const { openid, session_key } = wxData

    // 查找或创建用户
    let [users] = await pool.query('SELECT * FROM users WHERE openid = ?', [openid])
    if (users.length === 0) {
      await pool.query('INSERT INTO users (openid) VALUES (?)', [openid])
      ;[users] = await pool.query('SELECT * FROM users WHERE openid = ?', [openid])
    }

    const user = users[0]
    const token = generateToken(openid)

    res.json({
      code: 0,
      message: '登录成功',
      data: {
        token,
        user: {
          id: user.id,
          openid: user.openid,
          nickname: user.nickname,
          avatar: user.avatar,
          phone: user.phone,
          empNo: user.emp_no,
        }
      }
    })
  } catch (err) {
    console.error('登录错误:', err)
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 获取用户信息
app.get('/api/user/info', verifyToken, async (req, res) => {
  try {
    const [users] = await pool.query('SELECT * FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.status(404).json({ code: 404, message: '用户不存在' })
    }
    const u = users[0]
    res.json({
      code: 0,
      data: {
        id: u.id,
        openid: u.openid,
        nickname: u.nickname,
        avatar: u.avatar,
        phone: u.phone,
        empNo: u.emp_no,
      }
    })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 更新用户信息
app.post('/api/user/update', verifyToken, async (req, res) => {
  try {
    const { nickname, avatar, phone, empNo } = req.body
    const [result] = await pool.query(
      'UPDATE users SET nickname=?, avatar=?, phone=?, emp_no=? WHERE openid=?',
      [nickname || '', avatar || '', phone || '', empNo || '', req.openid]
    )
    res.json({ code: 0, message: '更新成功' })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// ============ 步数相关 ============

// 同步步数（小程序端调用 wx.getWeRunData 获取加密数据后，解密并上传）
app.post('/api/steps/sync', verifyToken, async (req, res) => {
  try {
    const { steps } = req.body // steps: [{date: 'YYYY-MM-DD', step: 12345}, ...]
    if (!Array.isArray(steps) || steps.length === 0) {
      return res.json({ code: 0, message: '无步数数据' })
    }

    const [users] = await pool.query('SELECT id FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.status(404).json({ code: 404, message: '用户不存在' })
    }
    const userId = users[0].id

    const values = steps.map(s => [
      userId, null, req.openid,
      s.date,
      Math.floor(s.step || 0),
      ((s.step || 0) * 0.7 / 1000).toFixed(3),
      'werun'
    ])

    // 使用 INSERT ... ON DUPLICATE KEY UPDATE 防止重复
    await pool.query(`
      INSERT INTO step_records (user_id, activity_id, openid, record_date, step_count, km, source)
      VALUES ?
      ON DUPLICATE KEY UPDATE step_count = VALUES(step_count), km = VALUES(km)
    `, [values])

    res.json({ code: 0, message: '同步成功', data: { count: steps.length } })
  } catch (err) {
    console.error('同步步数错误:', err)
    res.status(500).json({ code: 500, message: '同步失败' })
  }
})

// 获取用户步数记录
app.get('/api/steps/history', verifyToken, async (req, res) => {
  try {
    const { activityId, startDate, endDate, limit = 30 } = req.query

    let sql = 'SELECT * FROM step_records WHERE openid = ?'
    const params = [req.openid]

    if (startDate) {
      sql += ' AND record_date >= ?'
      params.push(startDate)
    }
    if (endDate) {
      sql += ' AND record_date <= ?'
      params.push(endDate)
    }
    if (activityId) {
      sql += ' AND activity_id = ?'
      params.push(parseInt(activityId))
    }

    sql += ' ORDER BY record_date DESC LIMIT ?'
    params.push(parseInt(limit))

    const [rows] = await pool.query(sql, params)
    res.json({ code: 0, data: rows })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 获取今日步数
app.get('/api/steps/today', verifyToken, async (req, res) => {
  try {
    const today = new Date().toISOString().split('T')[0]
    const [rows] = await pool.query(
      'SELECT * FROM step_records WHERE openid = ? AND record_date = ? AND activity_id IS NULL LIMIT 1',
      [req.openid, today]
    )
    if (rows.length === 0) {
      return res.json({ code: 0, data: { date: today, stepCount: 0, km: '0.000' } })
    }
    const r = rows[0]
    res.json({ code: 0, data: { date: r.record_date, stepCount: r.step_count, km: r.km } })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// ============ 活动相关 ============

// 创建活动
app.post('/api/activities', verifyToken, async (req, res) => {
  try {
    const {
      title, description, type, startDate, endDate,
      regStartDate, regEndDate, allowGroup, groups,
      requireName, requirePhone, requireEmail, requireEmpNo, requireNote,
      checkpoints
    } = req.body

    if (!title || !startDate || !endDate) {
      return res.status(400).json({ code: 400, message: '缺少必填字段' })
    }

    const [users] = await pool.query('SELECT * FROM users WHERE openid = ?', [req.openid])
    const user = users[0]

    const [result] = await pool.query(`
      INSERT INTO activities (
        title, description, type, start_date, end_date,
        reg_start_date, reg_end_date, allow_group, groups_json,
        checkpoints_json, require_name, require_phone, require_email,
        require_emp_no, require_note, creator_openid, creator_name
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `, [
      title, description || '', type || 'normal',
      startDate, endDate, regStartDate, regEndDate,
      allowGroup ? 1 : 0, JSON.stringify(groups || []),
      JSON.stringify(checkpoints || []),
      requireName ? 1 : 0, requirePhone ? 1 : 0, requireEmail ? 1 : 0,
      requireEmpNo ? 1 : 0, requireNote ? 1 : 0,
      req.openid, user.nickname || ''
    ])

    res.json({ code: 0, message: '创建成功', data: { id: result.insertId } })
  } catch (err) {
    console.error('创建活动错误:', err)
    res.status(500).json({ code: 500, message: '创建失败' })
  }
})

// 获取活动列表
app.get('/api/activities', verifyToken, async (req, res) => {
  try {
    const { status, type, page = 1, pageSize = 20 } = req.query
    let sql = 'SELECT * FROM activities WHERE 1=1'
    const params = []

    if (status) { sql += ' AND status = ?'; params.push(status) }
    if (type) { sql += ' AND type = ?'; params.push(type) }

    sql += ' ORDER BY created_at DESC LIMIT ? OFFSET ?'
    params.push(parseInt(pageSize), (parseInt(page) - 1) * parseInt(pageSize))

    const [rows] = await pool.query(sql, params)

    // 获取每个活动的成员数量
    for (const row of rows) {
      const [countResult] = await pool.query(
        'SELECT COUNT(*) as cnt FROM members WHERE activity_id = ?',
        [row.id]
      )
      row.memberCount = countResult[0].cnt
      row.groups = row.groups_json ? JSON.parse(row.groups_json) : []
      row.checkpoints = row.checkpoints_json ? JSON.parse(row.checkpoints_json) : []
      delete row.groups_json
      delete row.checkpoints_json
    }

    res.json({ code: 0, data: rows })
  } catch (err) {
    console.error('获取活动列表错误:', err)
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 获取单个活动详情
app.get('/api/activities/:id', verifyToken, async (req, res) => {
  try {
    const [rows] = await pool.query('SELECT * FROM activities WHERE id = ?', [parseInt(req.params.id)])
    if (rows.length === 0) {
      return res.status(404).json({ code: 404, message: '活动不存在' })
    }
    const row = rows[0]
    row.groups = row.groups_json ? JSON.parse(row.groups_json) : []
    row.checkpoints = row.checkpoints_json ? JSON.parse(row.checkpoints_json) : []
    delete row.groups_json
    delete row.checkpoints_json

    // 获取成员数量
    const [countResult] = await pool.query(
      'SELECT COUNT(*) as cnt FROM members WHERE activity_id = ?',
      [row.id]
    )
    row.memberCount = countResult[0].cnt

    // 获取活动期间每个成员的步数汇总
    const [members] = await pool.query(`
      SELECT m.*,
        COALESCE(s.today_step, 0) as today_step,
        COALESCE(s.yesterday_step, 0) as yesterday_step,
        COALESCE(s.week_step, 0) as week_step,
        COALESCE(s.month_step, 0) as month_step,
        COALESCE(s.total_step, 0) as total_step,
        COALESCE(s.km, 0.000) as km
      FROM members m
      LEFT JOIN (
        SELECT user_id,
          SUM(CASE WHEN record_date = CURDATE() THEN step_count ELSE 0 END) as today_step,
          SUM(CASE WHEN record_date = DATE_SUB(CURDATE(), INTERVAL 1 DAY) THEN step_count ELSE 0 END) as yesterday_step,
          SUM(CASE WHEN record_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY) THEN step_count ELSE 0 END) as week_step,
          SUM(CASE WHEN record_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY) THEN step_count ELSE 0 END) as month_step,
          SUM(step_count) as total_step,
          SUM(km) as km
        FROM step_records
        WHERE activity_id = ?
        GROUP BY user_id
      ) s ON m.user_id = s.user_id
      WHERE m.activity_id = ?
    `, [row.id, row.id])

    row.members = members

    // 是否已加入
    const [myMember] = await pool.query(
      'SELECT * FROM members WHERE activity_id = ? AND openid = ?',
      [row.id, req.openid]
    )
    row.isJoined = myMember.length > 0
    row.myMember = myMember[0] || null

    // 是否是创建者
    row.isCreator = row.creator_openid === req.openid

    res.json({ code: 0, data: row })
  } catch (err) {
    console.error('获取活动详情错误:', err)
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 删除活动（仅创建者可删）
app.delete('/api/activities/:id', verifyToken, async (req, res) => {
  try {
    const [rows] = await pool.query(
      'SELECT * FROM activities WHERE id = ? AND creator_openid = ?',
      [parseInt(req.params.id), req.openid]
    )
    if (rows.length === 0) {
      return res.status(403).json({ code: 403, message: '无权限删除' })
    }
    await pool.query('DELETE FROM activities WHERE id = ?', [parseInt(req.params.id)])
    res.json({ code: 0, message: '删除成功' })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 加入活动
app.post('/api/activities/:id/join', verifyToken, async (req, res) => {
  try {
    const { name, phone, email, empNo, note, group } = req.body
    const activityId = parseInt(req.params.id)

    const [users] = await pool.query('SELECT id FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.status(404).json({ code: 404, message: '用户不存在' })
    }
    const userId = users[0].id

    // 检查是否已加入
    const [exists] = await pool.query(
      'SELECT * FROM members WHERE activity_id = ? AND openid = ?',
      [activityId, req.openid]
    )
    if (exists.length > 0) {
      return res.json({ code: 0, message: '您已加入此活动', data: exists[0] })
    }

    // 插入成员
    const [result] = await pool.query(`
      INSERT INTO members (activity_id, user_id, openid, name, phone, email, emp_no, note, group_name)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    `, [activityId, userId, req.openid, name || '', phone || '', email || '', empNo || '', note || '', group || ''])

    res.json({ code: 0, message: '加入成功', data: { id: result.insertId } })
  } catch (err) {
    console.error('加入活动错误:', err)
    res.status(500).json({ code: 500, message: '加入失败' })
  }
})

// ============ 排行榜 ============

// 获取活动排行榜
app.get('/api/activities/:id/rank', verifyToken, async (req, res) => {
  try {
    const { tab = 'today', group } = req.query // tab: today|yesterday|week|month|total
    const activityId = parseInt(req.params.id)

    let dateCondition = ''
    if (tab === 'today') dateCondition = "AND record_date = CURDATE()"
    else if (tab === 'yesterday') dateCondition = "AND record_date = DATE_SUB(CURDATE(), INTERVAL 1 DAY)"
    else if (tab === 'week') dateCondition = "AND record_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY)"
    else if (tab === 'month') dateCondition = "AND record_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)"

    const groupCondition = group && group !== 'all' ? 'AND m.group_name = ?' : ''
    const params = group ? [activityId, group] : [activityId]

    let sql = `
      SELECT m.id, m.name, m.group_name as \`group\`, m.joined_at,
        COALESCE(SUM(s.step_count), 0) as step,
        COALESCE(SUM(s.km), 0.000) as km
      FROM members m
      LEFT JOIN step_records s ON m.user_id = s.user_id AND s.activity_id = m.activity_id ${dateCondition}
      WHERE m.activity_id = ? ${groupCondition}
      GROUP BY m.id, m.name, m.group_name, m.joined_at
    `

    if (tab === 'total') {
      sql = `
        SELECT m.id, m.name, m.group_name as \`group\`, m.joined_at,
          COALESCE(SUM(s.step_count), 0) as step,
          COALESCE(SUM(s.km), 0.000) as km
        FROM members m
        LEFT JOIN step_records s ON m.user_id = s.user_id AND s.activity_id = m.activity_id
        WHERE m.activity_id = ? ${groupCondition}
        GROUP BY m.id, m.name, m.group_name, m.joined_at
      `
    }

    sql += ' ORDER BY step DESC'

    const [rows] = await pool.query(sql, params)

    const ranked = rows.map((r, i) => ({
      rank: i + 1,
      id: r.id,
      name: r.name,
      group: r.group,
      step: parseInt(r.step),
      km: parseFloat(r.km).toFixed(2),
      joinedAt: r.joined_at,
    }))

    res.json({ code: 0, data: ranked })
  } catch (err) {
    console.error('获取排行榜错误:', err)
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// 获取分组总榜
app.get('/api/activities/:id/group-rank', verifyToken, async (req, res) => {
  try {
    const activityId = parseInt(req.params.id)
    const [activity] = await pool.query('SELECT groups_json FROM activities WHERE id = ?', [activityId])
    if (activity.length === 0) {
      return res.status(404).json({ code: 404, message: '活动不存在' })
    }

    const groups = JSON.parse(activity[0].groups_json || '[]')

    const [rows] = await pool.query(`
      SELECT m.group_name, COUNT(*) as memberCount,
        COALESCE(SUM(s.step_count), 0) as totalStep,
        COALESCE(SUM(s.km), 0.000) as totalKm
      FROM members m
      LEFT JOIN step_records s ON m.user_id = s.user_id AND s.activity_id = m.activity_id
      WHERE m.activity_id = ?
      GROUP BY m.group_name
      ORDER BY totalStep DESC
    `, [activityId])

    const ranked = rows.map((r, i) => ({
      rank: i + 1,
      name: r.group_name || '未分组',
      totalStep: parseInt(r.totalStep),
      totalKm: parseFloat(r.totalKm).toFixed(2),
      memberCount: parseInt(r.memberCount),
    }))

    res.json({ code: 0, data: ranked })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// ============ 打卡相关 ============

// 执行打卡
app.post('/api/checkins', verifyToken, async (req, res) => {
  try {
    const { activityId, checkpointId, checkpointName, latitude, longitude, totalKm } = req.body

    if (!activityId || !checkpointId) {
      return res.status(400).json({ code: 400, message: '参数不完整' })
    }

    const [users] = await pool.query('SELECT id FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.status(404).json({ code: 404, message: '用户不存在' })
    }
    const userId = users[0].id

    // 检查是否已打过卡
    const [exists] = await pool.query(
      'SELECT * FROM checkins WHERE activity_id = ? AND user_id = ? AND checkpoint_id = ?',
      [activityId, userId, checkpointId]
    )
    if (exists.length > 0) {
      return res.json({ code: 0, message: '已打过卡', data: exists[0] })
    }

    // 插入打卡记录
    const [result] = await pool.query(`
      INSERT INTO checkins (activity_id, user_id, openid, checkpoint_id, checkpoint_name, latitude, longitude, total_km)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    `, [activityId, userId, req.openid, checkpointId, checkpointName || '', latitude || 0, longitude || 0, totalKm || 0])

    // 更新打卡点的完成状态到activities表
    const [activity] = await pool.query('SELECT checkpoints_json FROM activities WHERE id = ?', [activityId])
    if (activity.length > 0) {
      const checkpoints = JSON.parse(activity[0].checkpoints_json || '[]')
      const cp = checkpoints.find(c => c.id === checkpointId)
      if (cp) {
        cp.completed = true
        cp.completedAt = new Date().toISOString()
        await pool.query('UPDATE activities SET checkpoints_json = ? WHERE id = ?',
          [JSON.stringify(checkpoints), activityId])
      }
    }

    res.json({ code: 0, message: '打卡成功', data: { id: result.insertId } })
  } catch (err) {
    console.error('打卡错误:', err)
    res.status(500).json({ code: 500, message: '打卡失败' })
  }
})

// 获取用户打卡记录
app.get('/api/checkins/:activityId', verifyToken, async (req, res) => {
  try {
    const activityId = parseInt(req.params.activityId)
    const [users] = await pool.query('SELECT id FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.json({ code: 0, data: [] })
    }
    const userId = users[0].id

    const [rows] = await pool.query(
      'SELECT * FROM checkins WHERE activity_id = ? AND user_id = ? ORDER BY checked_at ASC',
      [activityId, userId]
    )
    res.json({ code: 0, data: rows })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// ============ 导出数据 ============

// 导出活动数据（返回CSV格式）
app.get('/api/activities/:id/export', verifyToken, async (req, res) => {
  try {
    const activityId = parseInt(req.params.id)
    const { startDate, endDate } = req.query

    const [activity] = await pool.query('SELECT * FROM activities WHERE id = ?', [activityId])
    if (activity.length === 0) {
      return res.status(404).json({ code: 404, message: '活动不存在' })
    }
    const act = activity[0]

    let memberSql = 'SELECT * FROM members WHERE activity_id = ?'
    const memberParams = [activityId]
    const [members] = await pool.query(memberSql, memberParams)

    let stepSql = `
      SELECT user_id, SUM(CASE WHEN record_date = CURDATE() THEN step_count ELSE 0 END) as today_step,
        SUM(CASE WHEN record_date = DATE_SUB(CURDATE(), INTERVAL 1 DAY) THEN step_count ELSE 0 END) as yesterday_step,
        SUM(CASE WHEN record_date >= DATE_SUB(CURDATE(), INTERVAL 7 DAY) THEN step_count ELSE 0 END) as week_step,
        SUM(CASE WHEN record_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY) THEN step_count ELSE 0 END) as month_step,
        SUM(step_count) as total_step, SUM(km) as total_km
      FROM step_records WHERE activity_id = ? GROUP BY user_id
    `
    const [steps] = await pool.query(stepSql, [activityId])
    const stepMap = {}
    steps.forEach(s => { stepMap[s.user_id] = s })

    let csv = `活动步数统计\r\n`
    csv += `活动名称,${act.title}\r\n`
    csv += `活动时间,${act.start_date} 至 ${act.end_date}\r\n`
    csv += `导出时间,${new Date().toLocaleString('zh-CN')}\r\n`
    csv += `\r\n成员明细,,\r\n`
    csv += `序号,姓名,分组,今日步数,昨日步数,本周步数,本月步数,累计步数,累计公里,加入时间\r\n`

    members.forEach((m, i) => {
      const s = stepMap[m.user_id] || {}
      csv += `${i + 1},"${m.name}","${m.group_name || ''}",${s.today_step || 0},${s.yesterday_step || 0},${s.week_step || 0},${s.month_step || 0},${s.total_step || 0},${parseFloat(s.total_km || 0).toFixed(2)},"${m.joined_at}"\r\n`
    })

    res.setHeader('Content-Type', 'text/csv; charset=utf-8')
    res.setHeader('Content-Disposition', `attachment; filename=activity_${activityId}_${Date.now()}.csv`)
    res.send('\ufeff' + csv) // BOM for Excel UTF-8
  } catch (err) {
    console.error('导出错误:', err)
    res.status(500).json({ code: 500, message: '导出失败' })
  }
})

// ============ 我的数据统计 ============

// 获取用户统计数据
app.get('/api/user/stats', verifyToken, async (req, res) => {
  try {
    const [users] = await pool.query('SELECT id FROM users WHERE openid = ?', [req.openid])
    if (users.length === 0) {
      return res.json({ code: 0, data: { totalStep: 0, totalKm: '0.00', activityCount: 0, checkinCount: 0 } })
    }
    const userId = users[0].id

    const today = new Date().toISOString().split('T')[0]

    const [stepRows] = await pool.query(
      'SELECT SUM(step_count) as totalStep, SUM(km) as totalKm FROM step_records WHERE openid = ?',
      [req.openid]
    )
    const [activityRows] = await pool.query(
      'SELECT COUNT(DISTINCT activity_id) as cnt FROM members WHERE openid = ?',
      [req.openid]
    )
    const [checkinRows] = await pool.query(
      'SELECT COUNT(*) as cnt FROM checkins WHERE openid = ?',
      [req.openid]
    )
    const [todayRow] = await pool.query(
      'SELECT step_count FROM step_records WHERE openid = ? AND record_date = ? LIMIT 1',
      [req.openid, today]
    )

    res.json({
      code: 0,
      data: {
        todayStep: todayRow[0]?.step_count || 0,
        totalStep: parseInt(stepRows[0]?.totalStep || 0),
        totalKm: parseFloat(stepRows[0]?.totalKm || 0).toFixed(2),
        activityCount: parseInt(activityRows[0]?.cnt || 0),
        checkinCount: parseInt(checkinRows[0]?.cnt || 0),
      }
    })
  } catch (err) {
    res.status(500).json({ code: 500, message: '服务器错误' })
  }
})

// ============ 启动服务 ============
async function start() {
  try {
    await initDatabase()
    app.listen(PORT, () => {
      console.log(`🏃 健步行后端服务已启动: http://localhost:${PORT}`)
      console.log(`📊 API文档: http://localhost:${PORT}/api`)
    })
  } catch (err) {
    console.error('启动失败:', err)
    process.exit(1)
  }
}

start()
