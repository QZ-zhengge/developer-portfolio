# 健步行微信小程序 - 上线完整指南

## 项目结构

```
Wechtweb/
├── server/                    # 🖥️ 后端服务（Node.js + MySQL）
│   ├── server.js             # 主服务（Express + MySQL）
│   ├── package.json          # 依赖
│   ├── init.sql             # 数据库初始化脚本
│   └── .env.example         # 环境变量示例
├── utils/
│   └── api.js               # 网络请求层（登录/步数/活动API）
├── pages/
│   ├── home/                # 首页（步数+活动列表）
│   ├── leaderboard/         # 排行榜（6种榜单+搜索+导出）
│   ├── activity/            # 活动详情（分享+二维码+导出）
│   ├── create/              # 创建活动（普通/地图两种）
│   ├── join/                # 加入活动（表单报名）
│   ├── map/                 # 地图打卡（真实GPS+打卡）
│   └── my/                  # 我的（步数统计+授权管理）
├── images/                   # 图标资源
├── app.js                   # 小程序根实例（微信登录+步数）
├── app.json                 # 路由配置
└── project.config.json      # 微信开发者工具配置
```

---

## 一、上线前准备

### 1. 微信小程序账号
- 注册地址：https://mp.weixin.qq.com
- 完成认证（个人/企业）
- 获取 **AppID** 和 **AppSecret**

### 2. MySQL 数据库
- 推荐 MySQL 5.7+ 或 MySQL 8.0
- 创建数据库：`wechat_step`

### 3. 服务器
- 推荐：腾讯云/阿里云 Node.js 环境
- 或：本地开发 + 内网穿透（ngrok/frp）

---

## 二、后端部署（3分钟完成）

### 步骤1：安装依赖
```bash
cd Wechtweb/server
npm install
```

### 步骤2：配置环境变量
```bash
cp .env.example .env
# 编辑 .env，填入以下内容：
```

`.env` 文件内容：
```env
# 微信小程序 AppID 和 AppSecret（在 mp.weixin.qq.com 获取）
WECHAT_APPID=wx_your_appid_here
WECHAT_SECRET=your_appsecret_here

# MySQL 数据库连接
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=wechat_step

# JWT 密钥（随意填，建议随机字符串）
JWT_SECRET=any-random-secret-key

# 服务端口
PORT=3000
```

### 步骤3：初始化数据库
```bash
# 方式A：命令行
mysql -u root -p < init.sql

# 方式B：直接在 MySQL 客户端执行 init.sql 内容
```

### 步骤4：启动服务
```bash
# 开发环境
npm start
# 或 nodemon server.js（代码修改自动重启）

# 生产环境
NODE_ENV=production node server.js
# 推荐使用 PM2：
pm2 start server.js --name wechat-step
```

服务启动成功会显示：
```
🏃 健步行后端服务已启动: http://localhost:3000
✅ 数据库表初始化完成
```

---

## 三、小程序配置

### 1. 配置 AppID
在 `project.config.json` 中替换：
```json
"appid": "CHANGE_ME"
```

### 2. 配置服务器域名
在微信公众平台 → 开发管理 → 开发设置 → 服务器域名，添加：
- `request 合法域名`：`https://your-server-domain.com`（或 `http://IP:PORT` 用于开发）
- `uploads 合法域名`：同上
- `download 合法域名`：同上

> 开发阶段可临时在微信开发者工具中勾选"不校验合法域名"

### 3. 权限配置（app.json 已有）
- `scope.userLocation`：地图定位权限 ✅
- `scope.werun`：微信运动步数 ✅

---

## 四、微信小程序真实API说明

### 1. 微信运动步数（真实数据）
```javascript
wx.getWeRunData()  // 获取加密步数数据
```
- 用户首次使用时弹出授权
- 数据来源：微信运动（真实每日步数）
- 无需手动输入，完全自动获取
- **注意**：微信限制每天只能同步一次真实数据

### 2. 位置服务（真实GPS）
```javascript
wx.getLocation({ type: 'gcj02' })  // 获取当前位置
```
- 用于地图打卡时的位置校验
- 用户需授权位置权限

### 3. 微信登录（获取openid）
```javascript
wx.login()  // 获取临时code
// → 发送到后端 → 换取 openid + SessionKey + JWT Token
```
- 每次打开小程序自动静默登录
- Token 有效期30天

### 4. 分享功能
- `onShareAppMessage`：分享给好友/群
- `onShareTimeline`：分享到朋友圈
- 支持带参数分享（活动ID）

---

## 五、API接口文档

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/wechat/login` | POST | 微信code登录 |
| `/api/user/info` | GET | 获取用户信息 |
| `/api/user/update` | POST | 更新用户信息 |
| `/api/user/stats` | GET | 用户统计数据 |
| `/api/steps/sync` | POST | 同步步数到后端 |
| `/api/steps/today` | GET | 获取今日步数 |
| `/api/steps/history` | GET | 步数历史记录 |
| `/api/activities` | GET | 获取活动列表 |
| `/api/activities` | POST | 创建活动 |
| `/api/activities/:id` | GET | 活动详情 |
| `/api/activities/:id` | DELETE | 删除活动 |
| `/api/activities/:id/join` | POST | 加入活动 |
| `/api/activities/:id/rank` | GET | 排行榜（支持tab参数） |
| `/api/activities/:id/group-rank` | GET | 分组总榜 |
| `/api/activities/:id/export` | GET | 导出CSV |
| `/api/checkins` | POST | 执行打卡 |
| `/api/checkins/:activityId` | GET | 打卡记录 |

---

## 六、功能清单

| 功能 | 状态 | 说明 |
|------|------|------|
| 微信一键登录 | ✅ | 自动静默登录 |
| 真实步数获取 | ✅ | 微信运动API |
| 步数同步到云 | ✅ | 后端存储 |
| 创建活动 | ✅ | 普通/地图两种 |
| 加入活动 | ✅ | 表单报名 |
| 排行榜（6种）| ✅ | 今日/昨日/本周/本月/总榜/分组 |
| 搜索成员 | ✅ | 前端实时过滤 |
| 导出CSV | ✅ | Excel直接打开 |
| 地图打卡 | ✅ | 真实GPS校验 |
| 打卡记录 | ✅ | 云端存储 |
| 分享活动 | ✅ | 微信好友/朋友圈 |
| 小程序码 | ✅ | 生成邀请码 |
| 分组管理 | ✅ | A/B/C/D组等 |
| 离线模式 | ✅ | 网络失败时自动降级 |

---

## 七、常见问题

**Q: 微信运动步数获取失败？**
A: 用户需在微信中开启「微信运动」（我→设置→通用→辅助功能→微信运动）

**Q: 地图打卡位置不准？**
A: 确认手机GPS开启，且在开阔地带使用

**Q: 分享到朋友圈没反应？**
A: 需要小程序审核通过后在mp后台开通「朋友圈」分享能力

**Q: 数据库连接失败？**
A: 检查MySQL是否启动，密码是否正确，确认数据库已创建

**Q: 后端需要HTTPS吗？**
A: 微信小程序正式版强制HTTPS；开发阶段可在开发者工具中勾选"不校验"
