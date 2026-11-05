# 私有云工具 - SPEC.md

## 1. 项目概述

**项目名称**：私有云盘（Private Cloud Disk）
**项目类型**：Web 文件管理工具
**核心功能**：在网页上展示服务器指定目录中的文件，并支持文件的上传与下载
**目标用户**：企业内部或私人使用的文件共享场景

---

## 2. 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 后端 | Python + FastAPI | 高性能 ASGI 框架，支持异步文件操作 |
| 前端 | HTML + CSS + JS（原生） | 轻量静态页面，无需构建 |
| 数据库 | MySQL | 存储用户、文件记录、操作日志 |
| 文件存储 | 本地文件系统 | 直接操作服务器指定目录 |

---

## 3. 数据库设计

### 表结构

#### `users` - 用户表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| username | VARCHAR(50) | 用户名（唯一） |
| password_hash | VARCHAR(128) | 密码（SHA256） |
| created_at | DATETIME | 创建时间 |
| last_login | DATETIME | 最后登录时间 |

#### `file_records` - 文件记录表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| file_path | VARCHAR(512) | 文件相对路径 |
| file_name | VARCHAR(255) | 文件名 |
| file_size | BIGINT | 文件大小（字节） |
| is_folder | TINYINT(1) | 是否为文件夹（0=文件，1=文件夹） |
| upload_user_id | INT | 上传用户ID |
| uploaded_at | DATETIME | 上传时间 |
| updated_at | DATETIME | 更新时间 |

#### `operation_logs` - 操作日志表
| 字段 | 类型 | 说明 |
|------|------|------|
| id | INT AUTO_INCREMENT | 主键 |
| user_id | INT | 操作用户ID |
| operation | VARCHAR(20) | 操作类型（upload/download/delete） |
| file_path | VARCHAR(512) | 文件路径 |
| file_name | VARCHAR(255) | 文件名 |
| ip_address | VARCHAR(45) | 操作者IP |
| created_at | DATETIME | 操作时间 |
| status | VARCHAR(20) | 状态（success/fail） |

---

## 4. 功能模块

### 4.1 用户认证
- **登录**：用户名 + 密码，JWT Token 认证
- **注册**：仅限管理员（初始管理员在配置文件中设定）
- **会话**：Token 有效期 24 小时

### 4.2 文件浏览
- **根目录配置**：管理员配置可访问的根目录路径
- **目录展示**：列表形式展示当前目录下的文件和文件夹
- **文件信息**：文件名、大小、修改时间、上传者
- **导航**：支持进入子文件夹，支持返回上级目录

### 4.3 文件上传
- **单文件上传**：选择本地文件后直接上传
- **文件覆盖**：同名文件可选择覆盖或保留
- **进度显示**：显示上传进度条
- **大小限制**：配置文件限制单文件最大大小（默认 100MB）

### 4.4 文件下载
- **直接下载**：点击文件名直接下载
- **批量打包下载**：选择多个文件后打包为 zip 下载（待扩展）

### 4.5 文件删除
- **删除文件**：删除指定文件
- **删除文件夹**：删除文件夹及其内容（递归删除）

---

## 5. API 设计

### 认证
| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/auth/login | 用户登录 |
| POST | /api/auth/register | 用户注册（管理员） |
| GET | /api/auth/me | 获取当前用户信息 |

### 文件操作
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/files | 列出目录文件 |
| POST | /api/files/upload | 上传文件 |
| GET | /api/files/download/{file_path} | 下载文件 |
| DELETE | /api/files/{file_path} | 删除文件 |
| GET | /api/files/info/{file_path} | 获取文件信息 |

### 管理
| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/admin/logs | 操作日志查询 |
| GET | /api/admin/users | 用户列表 |

---

## 6. 前端页面

### 6.1 登录页（login.html）
- 用户名输入框
- 密码输入框
- 登录按钮
- 错误提示区域

### 6.2 文件管理页（index.html）
- 顶部导航栏（用户名、注销按钮、根目录显示）
- 面包屑导航（当前路径，可点击返回）
- 文件列表表格（勾选框、文件名、类型、大小、修改时间、操作）
- 底部工具栏（上传按钮、刷新、返回上级）
- 上传弹窗（拖拽上传、文件选择）

---

## 7. 配置文件（config.yaml）

```yaml
database:
  host: localhost
  port: 3306
  username: root
  password: password
  name: private_cloud

app:
  host: 0.0.0.0
  port: 8000
  root_directory: /path/to/storage  # 可访问的根目录
  max_file_size: 104857600        # 100MB
  jwt_secret: your-secret-key
  jwt_expire_hours: 24

admin:
  username: admin
  password: admin123  # 初始管理员密码
```

---

## 8. 项目结构

```
z:/personal_tools/WebFiles/
├── config.yaml              # 配置文件
├── SPEC.md                  # 本规格文档
├── requirements.txt         # Python依赖
├── main.py                  # FastAPI 入口
├── database.py              # 数据库连接与初始化
├── models.py                # 数据模型
├── schemas.py               # Pydantic 模型
├── routers/
│   ├── auth.py              # 认证路由
│   ├── files.py            # 文件操作路由
│   └── admin.py             # 管理路由
├── services/
│   └── file_service.py      # 文件操作服务
├── static/
│   ├── css/
│   │   └── style.css        # 样式文件
│   └── js/
│       └── app.js           # 前端脚本
├── templates/
│   ├── login.html           # 登录页
│   └── index.html           # 文件管理页
└── logs/                    # 日志目录
```

---

## 9. 验收标准

1. ✅ 用户可以登录和注销
2. ✅ 可以浏览指定目录下的所有文件和文件夹
3. ✅ 可以上传文件到当前目录
4. ✅ 可以下载服务器上的文件
5. ✅ 可以删除指定文件或文件夹
6. ✅ 前端界面简洁易用，支持响应式布局
7. ✅ 所有操作记录写入日志表
8. ✅ 配置文件可自定义根目录和参数