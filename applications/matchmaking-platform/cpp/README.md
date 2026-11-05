# Integrated Project C++ - 动融配对平台

## 项目概述

本项目是 Python 版本的一对一 C++ 重构，使用 CMake 构建系统。

**原项目**：integrated_project (Python/FastAPI)
**重构项目**：integrated_project_cpp (C++/Crow)

## 技术栈

| 组件 | 技术 |
|------|------|
| Web 框架 | Crow (C++ Web Framework) |
| 数据库驱动 | libmariadb (MariaDB Connector/C) |
| JSON 处理 | nlohmann/json |
| 加密 | OpenSSL |
| JWT | jwt-cpp |
| HTTP 客户端 | libcurl (短信服务) |

## 项目结构

```
integrated_project_cpp/
├── CMakeLists.txt          # 主 CMake 配置
├── build.bat               # Windows 编译脚本
├── README.md               # 项目说明文档
├── frontend/               # 前端静态文件
│   ├── admin_app/          # 管理端页面
│   │   └── index.html
│   ├── public/             # 公共页面
│   │   ├── agreement.html
│   │   └── welcome.html
│   └── user_app/           # 用户端页面
│       └── index.html
├── uploads/                # 用户上传文件目录
├── include/                # 头文件目录
│   ├── apps/               # 应用层头文件
│   │   ├── admin_app/
│   │   │   ├── router.h
│   │   │   └── service.h
│   │   ├── user_app/
│   │   │   ├── router.h
│   │   │   └── service.h
│   │   └── web_app/
│   │       └── router.h
│   └── core/               # 核心模块头文件
│       ├── config.h        # 配置管理
│       ├── database.h      # 数据库连接池
│       ├── exceptions.h    # 自定义异常
│       ├── security.h      # 密码哈希/JWT
│       └── sms.h           # 短信服务
└── src/                    # 源文件目录
    ├── apps/               # 应用层实现
    │   ├── admin_app/
    │   │   ├── router.cpp
    │   │   └── service.cpp
    │   ├── user_app/
    │   │   ├── router.cpp
    │   │   └── service.cpp
    │   └── web_app/
    │       └── router.cpp
    ├── core/               # 核心模块实现
    │   ├── config.cpp
    │   ├── database.cpp
    │   ├── exceptions.cpp
    │   ├── security.cpp
    │   ├── sms.cpp
    │   └── uuid_util.cpp
    └── main.cpp            # 主程序入口
```

## 功能模块

### Core 核心模块

| 模块 | 功能 |
|------|------|
| config | 全局配置管理，从环境变量读取 |
| database | MySQL/MariaDB 连接池管理 |
| security | PBKDF2 密码哈希、JWT 签发与验证 |
| exceptions | 统一异常处理（401/403/404/500 等） |
| sms | 阿里云短信服务封装 |
| uuid_util | UUID 生成工具 |

### Apps 应用层

| 应用 | 功能 |
|------|------|
| web_app | 首页、欢迎页面、用户协议页面 |
| user_app | 用户登录、验证码、订单创建、匹配流程、在线人数统计 |
| admin_app | 管理员登录、表格 CRUD、文件上传、在线配置管理 |

## 依赖安装

### Windows (使用 vcpkg)

```powershell
# 进入 vcpkg 目录
cd vcpkg

# 安装所有依赖
.\vcpkg install crow:x64-windows libmariadb:x64-windows nlohmann-json:x64-windows openssl:x64-windows
```

**注意**：需要先安装 Visual Studio 2026 或 2022，并勾选 **"使用 C++ 的桌面开发"** 工作负载。

### Linux

```bash
sudo apt-get install libcrow-dev libmariadb-dev libnlohmann-json-dev libssl-dev libcurl4-openssl-dev
```

## 编译运行

### Windows

**方法 1：使用编译脚本（推荐）**

```powershell
# 进入项目目录
cd integrated_project_cpp

# 运行编译脚本
.\build.bat

# 运行程序
.\build\main.exe
```

**方法 2：手动编译**

```powershell
# 创建 build 目录
mkdir build
cd build

# 配置 CMake
cmake -G "Visual Studio 18 2026" -A x64 -DCMAKE_BUILD_TYPE=Release ..

# 编译
cmake --build . --config Release --target main
```

### Linux

```bash
# 创建 build 目录
mkdir build && cd build

# 配置 CMake
cmake .. -DCMAKE_BUILD_TYPE=Release

# 编译
make -j4

# 运行
./main
```

## 可执行文件位置

| 生成器 | 路径 |
|--------|------|
| Visual Studio | `build\Release\main.exe` |
| MinGW/Ninja | `build\main.exe` |
| Debug | `build\Debug\main.exe` |

## 访问地址

- **首页**: http://localhost:8080/
- **用户端**: http://localhost:8080/user
- **管理端**: http://localhost:8080/admin
- **用户协议**: http://localhost:8080/agreement

**默认管理员账号**：请使用本地配置

## 配置说明

配置项通过环境变量设置，默认值如下：

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| MYSQL_HOST | 192.0.2.1 | 数据库主机 |
| MYSQL_PORT | 3306 | 数据库端口 |
| MYSQL_USER | root | 数据库用户名 |
| MYSQL_PASSWORD | Dr@20250611 | 数据库密码 |
| MYSQL_DB | match_db | 数据库名 |
| SECRET_KEY | change-me-in-production | JWT 签名密钥 |
| DEFAULT_PORT | 8080 | 服务端口 |
| ADMIN_PORT | 8010 | 管理员端口 |

### 设置环境变量示例

**Windows PowerShell**:
```powershell
$env:MYSQL_HOST = "localhost"
$env:MYSQL_PASSWORD = "CHANGE_ME"
$env:SECRET_KEY = "CHANGE_ME"
```

**Linux Bash**:
```bash
export MYSQL_HOST=localhost
export MYSQL_PASSWORD=your_password
export SECRET_KEY=your-secret-key
```

## 数据库初始化

首次运行时，系统会自动：
1. 创建数据库（如果不存在）
2. 创建所有必要的表
3. 插入省份、城市等基础数据
4. 设置站点配置（在线人数等）

**数据库表结构**：
- provinces - 省份表
- cities - 城市表
- users - 用户表
- verify_codes - 验证码表
- orders - 订单表
- agents - 真实顾问表
- fake_agents - 演示顾问表
- admins - 管理员表
- site_config - 站点配置表
- user_login_stats - 登录统计表
- agreement - 用户协议表

## API 接口

### 用户端 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/send_code | 发送验证码 |
| POST | /api/login | 手机号+验证码登录 |
| GET | /api/provinces | 获取省份列表 |
| GET | /api/cities/{province_id} | 获取城市列表 |
| GET | /api/available_cities | 获取有客服的城市 |
| POST | /api/order | 创建订单 |
| POST | /api/match/step | 匹配流程 |
| GET | /api/agent/qr/{id} | 获取客服二维码 |
| GET | /api/user/orders | 获取用户订单 |
| POST | /api/payment/confirm | 确认支付 |
| GET | /api/online_count | 获取在线人数 |
| GET | /api/agreement | 获取用户协议 |

### 管理端 API

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/admin/login | 管理员登录 |
| GET | /api/admin/tables | 获取所有表名 |
| GET | /api/admin/table/{name} | 获取表数据 |
| POST | /api/admin/table/{name} | 新增记录 |
| PUT | /api/admin/table/{name}/{id} | 更新记录 |
| DELETE | /api/admin/table/{name}/{id} | 删除记录 |
| POST | /api/admin/upload/agent_qr/{id} | 上传客服二维码 |
| GET | /api/admin/online_config | 获取在线配置 |
| PUT | /api/admin/online_config | 更新在线配置 |
| GET | /api/admin/admins | 获取管理员列表 |
| POST | /api/admin/admins | 创建管理员 |
| DELETE | /api/admin/admins/{id} | 删除管理员 |
| POST | /api/admin/agreement | 上传用户协议 |

## 注意事项

1. **首次运行**：确保 MySQL/MariaDB 服务已启动
2. **权限**：确保数据库用户有创建数据库和表的权限
3. **生产环境**：
   - 修改 `SECRET_KEY` 环境变量
   - 修改数据库密码
   - 配置 CORS Origins
4. **短信服务**：确保阿里云 AccessKey 配置正确
5. **文件上传**：确保 `uploads` 目录有写入权限

## 常见问题

### Q: CMake 找不到 Visual Studio
**A**: 需要安装 Visual Studio 并勾选 **"使用 C++ 的桌面开发"** 工作负载。

### Q: vcpkg 安装失败
**A**: 确保 vcpkg 是最新版本，运行 `git pull` 同步最新代码。

### Q: 编译报错 "mariadb-connector-c not found"
**A**: vcpkg 中正确的包名是 `libmariadb`，不是 `mariadb-connector-c`。

### Q: 可执行文件找不到
**A**: 
- Visual Studio 生成器：`build\Release\main.exe`
- MinGW/Ninja：`build\main.exe`
- Debug：`build\Debug\main.exe`

## 许可证

本项目仅供学习参考使用。