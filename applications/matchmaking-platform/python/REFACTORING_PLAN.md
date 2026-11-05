# 项目重构方案

## 一、现有架构问题分析

| 问题 | 说明 |
|------|------|
| **双入口冗余** | 存在 `main.py` 和 `user_portal/`、`admin_portal/` 三套独立 FastAPI 应用，代码重复 |
| **app/api/ 功能分散** | 用户端和管理端 API 在 `app/api/` 下混在一起，职责不清 |
| **user_portal 是冗余副本** | `user_portal/` 与 `app/api/user.py` 功能完全重复，维护成本高 |
| **前后端混在一起** | `static/` 目录混杂了用户端、管理端、协议页、欢迎页 |
| **脚本散落** | `scripts/` 与 `app/` 分离，初始化脚本应该在项目根目录或统一 scripts/ |
| **core/ 依赖方向混乱** | `app/core/config.py` 硬编码了默认凭证，与 `user_portal/sms_config.py` 重复 |
| **PyInstaller 路径耦合** | `__init__.py` 中的路径工具与 frozen 模式深度耦合，难以独立测试 |

## 二、重构目标

1. **单入口 + 多应用**：所有功能通过 `main.py` 统一入口，按路径分发到不同 App
2. **共享 core 层**：配置、数据库、安全、短信等基础服务集中管理
3. **apps/ 应用层**：每个业务模块独立为 App，包含自己的路由、模型、服务
4. **frontend/ 前端分离**：前后端完全分离，前端结构清晰
5. **可插拔**：新增客服端/运营端只需新建 app，不影响现有代码
6. **文档化**：每个模块有明确的职责说明

## 三、重构后的目录结构

```
dongrong_project/                      # 项目根目录（可重命名）
├── run.py                            # 统一启动入口
├── requirements.txt                  # 依赖
├── pyproject.toml                    # 项目元数据（可选）
│
├── core/                             # 共享核心模块（纯工具，不含业务）
│   ├── __init__.py
│   ├── config.py                     # 全局配置（从环境变量读取）
│   ├── database.py                   # 数据库连接（异步+同步）
│   ├── security.py                   # 密码/Token工具
│   ├── sms.py                        # 阿里云短信服务
│   └── exceptions.py                 # 全局自定义异常
│
├── apps/                             # 业务应用层
│   ├── __init__.py
│   ├── user_app/                     # 用户端应用
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI App（/user 路径）
│   │   ├── router.py                 # 路由定义
│   │   ├── service.py                # 业务逻辑
│   │   ├── models.py                 # Pydantic模型
│   │   └── schemas.py                 # 数据库Schema（可选）
│   │
│   ├── admin_app/                    # 管理端应用
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI App（/admin 路径）
│   │   ├── router.py                 # 路由定义
│   │   ├── service.py                # 业务逻辑
│   │   ├── models.py                 # Pydantic模型
│   │   └── schemas.py
│   │
│   └── web_app/                      # 网站首页/协议等
│       ├── __init__.py
│       ├── main.py
│       └── router.py
│
├── frontend/                         # 前端资源（完全分离）
│   ├── user_app/                    # 用户端页面
│   │   └── index.html
│   ├── admin_app/                  # 管理端页面
│   │   ├── index.html
│   │   ├── css/
│   │   └── js/
│   └── public/                      # 公共资源（协议、欢迎页等）
│       ├── agreement.html
│       └── welcome.html
│
├── scripts/                         # 运维脚本
│   ├── init_db.py                   # 数据库初始化
│   ├── test_db.py                   # 数据库连通性测试
│   ├── install_deps.py              # 安装依赖
│   ├── load_test.py                 # Locust负载测试
│   └── update_agents.py             # 批量更新客服region
│
├── migrations/                      # 数据库迁移（可选）
│   └── init_schema.sql
│
├── tests/                           # 测试目录（预留）
│   ├── test_user_app.py
│   ├── test_admin_app.py
│   └── conftest.py
│
└── docs/                            # 文档（预留）
    └── README.md
```

## 四、路由映射

| 路径 | App | 功能 |
|------|-----|------|
| `/` | web_app | 网站首页 |
| `/user` | user_app | 用户端页面 |
| `/admin` | admin_app | 管理端页面 |
| `/agreement` | web_app | 用户协议 |
| `/api/*` | user_app | 用户端API |
| `/api/admin/*` | admin_app | 管理端API |

## 五、core 模块设计

### 5.1 config.py
```python
from pydantic_settings import BaseSettings
class Settings(BaseSettings):
    MYSQL_HOST: str = "localhost"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "guojiaqi"
    MYSQL_DB: str = "match_db"
    SECRET_KEY: str = "change-me-in-production"
    ADMIN_PASSWORD_HASH: str = "$pbkdf2-sha256$29000$..."
    # 阿里云短信
    SMS_ACCESS_KEY_ID: str
    SMS_ACCESS_KEY_SECRET: str
    SMS_SIGN_NAME: str = "动融体育科技有限公司"
    SMS_TEMPLATE_CODE: str = "SMS_505670015"
    class Config:
        env_file = ".env"
```

### 5.2 sms.py
```python
from core.config import settings
def send_sms(phone: str, code: str): ...
```

### 5.3 exceptions.py
```python
class AppException(Exception):
    def __init__(self, code: int, message: str): ...

class UnauthorizedException(AppException): ...
class ForbiddenException(AppException): ...
class NotFoundException(AppException): ...
```

## 六、apps 模块设计

每个 app 内部：
- `main.py`：创建 FastAPI App，注册自己的路由中间件
- `router.py`：定义 API 路由，调用 service 层
- `service.py`：业务逻辑，数据加工
- `models.py`：Pydantic 请求/响应模型

app 之间通过导入 `core/` 中的工具进行协作，不直接相互依赖。

## 七、迁移原则

1. **不改变业务逻辑**：只重新组织代码结构，不修改任何功能行为
2. **渐进式迁移**：先建立新结构，再逐步迁移文件
3. **路径兼容**：旧的 `static/` 路径通过别名兼容，不影响前端资源引用
4. **Git 保留历史**：所有文件通过 `git mv` 移动，保留提交历史
5. **向后兼容**：旧的 `/user_portal` 和 `/admin_portal` 路径通过重定向保留

## 八、注意事项

- ⚠️ **硬编码凭证**：`sms_config.py` 中的阿里云凭证需要迁移到 `core/config.py`，原文件删除
- ⚠️ **PyInstaller 路径**：`core/` 中的路径函数需要兼容新的目录结构
- ⚠️ **数据库 Schema**：`app/core/database.py` 中的 DDL 语句迁移到 `migrations/init_schema.sql`
- ⚠️ **测试覆盖**：重构后需要通过 `scripts/test_db.py` 验证数据库连通性
