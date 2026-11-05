# WebFiles 私有文件服务 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [database.py](database.py) | 数据库接入。可从 `User` 、 `FileRecord` 、 `OperationLog` 、 `load_config` 开始 |
| [main.py](main.py) | FastAPI 与页面入口。可从 `lifespan` 、 `root` 、 `index` 、 `static_files` 开始 |
| [routers/admin.py](routers/admin.py) | 定义 HTTP 请求入口、参数或响应。可从 `get_logs` 、 `get_users` 、 `get_stats` 开始 |
| [routers/auth.py](routers/auth.py) | 认证。可从 `load_config` 、 `verify_password` 、 `get_password_hash` 、 `create_access_token` 开始 |
| [routers/files.py](routers/files.py) | 文件接口。可从 `log_operation` 、 `get_files` 、 `upload` 、 `download` 开始 |
| [schemas.py](schemas.py) | 该目录下的业务实现或工具代码。可从 `UserLogin` 、 `UserCreate` 、 `UserResponse` 、 `Config` 开始 |
| [services/file_service.py](services/file_service.py) | 路径与文件操作。可从 `load_config` 、 `get_root_directory` 、 `validate_path` 、 `list_directory` 开始 |
| [static/css/style.css](static/css/style.css) | 定义界面样式与布局 |
| [static/js/app.js](static/js/app.js) | 应用或子模块入口。可从 `apiRequest` 、 `login` 、 `logout` 、 `loadFiles` 开始 |
| [templates/index.html](templates/index.html) | 应用或子模块入口 |
| [templates/login.html](templates/login.html) | 定义界面结构与交互 |

本页列出 11 个可阅读的项目文件，以及 0 个第三方或生成文件。
