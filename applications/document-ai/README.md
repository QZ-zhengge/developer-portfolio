# SoftCup - 智能简历优化与 AIGC 检测平台

基于 Flask + MySQL + DeepSeek AI 的智能文档优化平台。

## 功能特性

### 1. 智能简历优化
- 多维度简历评分（结构、内容、格式）
- AI 深度分析优缺点
- 专业优化建议
- 一键生成优化版简历

### 2. 论文 AIGC 检测
- 类似知网的 AIGC 检测逻辑
- 精准识别 AI 生成内容
- 详细风险分析报告
- 智能降重改写建议

### 3. RESTful API
- 完整的 API 接口
- JSON 格式响应
- 支持第三方集成

## 技术栈

- **后端**: Flask + Flask-SQLAlchemy + Flask-Login
- **数据库**: MySQL
- **AI 服务**: DeepSeek API
- **前端**: Bootstrap 5 + Jinja2 模板
- **文档处理**: python-docx, PyPDF2

## 项目结构

```
softcup/
├── app/
│   ├── models/          # 数据模型
│   ├── routes/          # 路由蓝图
│   ├── services/        # 业务服务
│   ├── utils/           # 工具函数
│   ├── templates/       # HTML 模板
│   └── static/          # 静态文件
├── config.py            # 配置文件
├── run.py               # 程序入口
├── test_app.py          # 测试脚本
├── requirements.txt     # 依赖列表
├── deploy.sh            # Linux/macOS 部署脚本
├── deploy.ps1           # Windows 部署脚本
└── .env.example         # 环境变量示例
```

## 快速开始

### 方式一：使用部署脚本

**Windows:**
```powershell
.\deploy.ps1
```

**Linux/macOS:**
```bash
chmod +x deploy.sh
./deploy.sh
```

### 方式二：手动部署

#### 1. 克隆项目

```bash
cd softcup
```

#### 2. 创建虚拟环境

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

#### 3. 安装依赖

```bash
pip install -r requirements.txt
```

#### 4. 配置环境变量

复制 `.env.example` 为 `.env`，并填写你的配置：

```bash
cp .env.example .env
```

编辑 `.env` 文件，配置数据库和 DeepSeek API 密钥。

#### 5. 创建数据库

在 MySQL 中创建数据库：

```sql
CREATE DATABASE softcup_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 6. 初始化数据库

```bash
flask init-db
```

#### 7. 运行应用

```bash
python run.py
```

访问 http://localhost:5000

## 配置说明

所有配置项集中在 `config.py` 中，支持通过环境变量覆盖：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| SECRET_KEY | Flask 密钥 | - |
| MYSQL_HOST | 数据库主机 | localhost |
| MYSQL_PORT | 数据库端口 | 3306 |
| MYSQL_USER | 数据库用户名 | root |
| MYSQL_PASSWORD | 数据库密码 | - |
| MYSQL_DB | 数据库名 | softcup_db |
| DEEPSEEK_API_KEY | DeepSeek API 密钥 | - |
| DEEPSEEK_API_BASE | DeepSeek API 地址 | https://api.deepseek.com/v1 |
| DEEPSEEK_MODEL | 使用的模型 | deepseek-chat |
| LOG_LEVEL | 日志级别 | INFO |

## 使用说明

### 1. 注册/登录
- 访问首页点击注册创建账号
- 或使用已有账号登录

### 2. 简历优化
- 进入"简历优化"页面
- 上传简历文件（支持 PDF、Word、TXT）
- 等待 AI 分析完成
- 查看分析结果和优化建议

### 3. 论文 AIGC 检测
- 进入"AIGC检测"页面
- 上传论文文件
- 等待检测完成
- 查看检测报告和降重建议

### 4. API 使用

访问 `/api-docs` 查看完整 API 文档。

**示例请求：**

```bash
# 获取统计信息
curl -X GET http://localhost:5000/api/v1/stats \
  -H "Cookie: session=your_session_cookie"

# 获取简历列表
curl -X GET http://localhost:5000/api/v1/resumes \
  -H "Cookie: session=your_session_cookie"

# 文本改写
curl -X POST http://localhost:5000/api/v1/rewrite \
  -H "Content-Type: application/json" \
  -H "Cookie: session=your_session_cookie" \
  -d '{"text": "需要改写的文本", "style": "academic"}'
```

## 测试

运行测试：

```bash
python test_app.py
```

## 生产部署

### 使用 Gunicorn

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "run:create_app('production')"
```

### 使用 Nginx 反向代理

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 二次开发

项目采用模块化设计，各模块职责清晰：

- **models/**: 数据模型定义
- **routes/**: 路由和视图函数
- **services/**: 业务逻辑封装
- **utils/**: 通用工具函数

添加新功能时，建议遵循现有代码结构，保持低耦合度。

## 日志

日志文件位于 `logs/app.log`，支持轮转和分级记录。

查看日志：

```bash
tail -f logs/app.log
```

## 许可证

MIT License

## 更新日志

### v1.0.0 (2024-04-18)
- 初始版本发布
- 简历优化功能
- 论文 AIGC 检测功能
- RESTful API 接口
- 用户认证系统
