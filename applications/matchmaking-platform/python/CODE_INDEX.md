# 动融配对平台 Python 主版 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [app/__init__.py](app/__init__.py) | 该目录下的业务实现或工具代码 |
| [app/api/__init__.py](app/api/__init__.py) | 定义 HTTP 请求入口、参数或响应 |
| [app/api/admin.py](app/api/admin.py) | 定义 HTTP 请求入口、参数或响应 |
| [app/api/user.py](app/api/user.py) | 定义 HTTP 请求入口、参数或响应 |
| [app/core/__init__.py](app/core/__init__.py) | 该目录下的业务实现或工具代码 |
| [app/core/config.py](app/core/config.py) | 配置构建、应用启动或环境参数 |
| [app/core/database.py](app/core/database.py) | 处理存储连接、表结构或数据迁移 |
| [app/core/security.py](app/core/security.py) | 该目录下的业务实现或工具代码 |
| [app/models.py](app/models.py) | 定义接口或业务数据结构 |
| [app/static/admin.html](app/static/admin.html) | 定义界面结构与交互 |
| [app/static/agreement.html](app/static/agreement.html) | 定义界面结构与交互 |
| [app/static/index.html](app/static/index.html) | 应用或子模块入口 |
| [app/static/index_html.py](app/static/index_html.py) | 该目录下的业务实现或工具代码 |
| [app/static/user.html](app/static/user.html) | 定义界面结构与交互 |
| [app/static_assets.py](app/static_assets.py) | 该目录下的业务实现或工具代码。可从 `_frontend_dir` 、 `get_index_html` 、 `get_admin_html` 、 `get_agreement_html` 开始 |
| [apps/__init__.py](apps/__init__.py) | 该目录下的业务实现或工具代码 |
| [apps/admin_app/__init__.py](apps/admin_app/__init__.py) | 该目录下的业务实现或工具代码 |
| [apps/admin_app/models.py](apps/admin_app/models.py) | 定义接口或业务数据结构。可从 `AdminLoginReq` 、 `TableUpdateReq` 、 `TableInsertReq` 、 `OnlineConfigReq` 开始 |
| [apps/admin_app/router.py](apps/admin_app/router.py) | 该目录下的业务实现或工具代码。可从 `admin_page` 、 `admin_login` 、 `list_tables` 、 `get_table` 开始 |
| [apps/admin_app/service.py](apps/admin_app/service.py) | 实现服务层逻辑或外部资源调用。可从 `_validate_table_name` 、 `_validate_column_name` 、 `_get_safe_columns` 、 `admin_login` 开始 |
| [apps/user_app/__init__.py](apps/user_app/__init__.py) | 该目录下的业务实现或工具代码 |
| [apps/user_app/models.py](apps/user_app/models.py) | 定义接口或业务数据结构。可从 `SendCodeReq` 、 `LoginReq` 、 `OrderCreateReq` 、 `MatchStepReq` 开始 |
| [apps/user_app/router.py](apps/user_app/router.py) | 该目录下的业务实现或工具代码。可从 `user_page` 、 `agreement_page` 、 `get_auth_user` 、 `send_code` 开始 |
| [apps/user_app/service.py](apps/user_app/service.py) | 实现服务层逻辑或外部资源调用。可从 `create_verify_code` 、 `get_latest_code_time` 、 `consume_verify_code` 、 `get_user_by_id` 开始 |
| [apps/web_app/__init__.py](apps/web_app/__init__.py) | 该目录下的业务实现或工具代码 |
| [apps/web_app/router.py](apps/web_app/router.py) | 该目录下的业务实现或工具代码。可从 `index_page` 、 `welcome_redirect` 开始 |
| [core/__init__.py](core/__init__.py) | 该目录下的业务实现或工具代码 |
| [core/config.py](core/config.py) | 配置构建、应用启动或环境参数。可从 `_get_project_root` 、 `static_dir` 、 `uploads_dir` 、 `user_app_static_dir` 开始 |
| [core/database.py](core/database.py) | 数据库连接。可从 `_create_database_if_not_exists` 、 `_init_schema_sync` 、 `init_pool` 、 `get_pool` 开始 |
| [core/exceptions.py](core/exceptions.py) | 该目录下的业务实现或工具代码。可从 `AppException` 、 `__init__` 、 `to_dict` 、 `UnauthorizedException` 开始 |
| [core/security.py](core/security.py) | 该目录下的业务实现或工具代码。可从 `hash_password` 、 `verify_password` 、 `create_user_token` 、 `create_admin_token` 开始 |
| [core/sms.py](core/sms.py) | 该目录下的业务实现或工具代码。可从 `send_verify_code` 开始 |
| [frontend/admin_app/index.html](frontend/admin_app/index.html) | 应用或子模块入口 |
| [frontend/public/agreement.html](frontend/public/agreement.html) | 定义界面结构与交互 |
| [frontend/public/pdf_viewer.html](frontend/public/pdf_viewer.html) | 定义界面结构与交互 |
| [frontend/public/welcome.html](frontend/public/welcome.html) | 定义界面结构与交互 |
| [frontend/user_app/index.html](frontend/user_app/index.html) | 应用或子模块入口 |
| [main.py](main.py) | 服务组装入口。可从 `_base` 、 `_frontend_dir` 、 `_uploads_dir` 、 `lifespan` 开始 |
| [run.py](run.py) | 应用或子模块入口。可从 `main` 开始 |
| [run_exe.py](run_exe.py) | 该目录下的业务实现或工具代码。可从 `run` 开始 |
| [schema.sql](schema.sql) | 表结构 |
| [scripts/init_db.py](scripts/init_db.py) | 提供运行、构建或部署辅助。可从 `get_conn` 、 `create_admins_table` 、 `create_user_login_stats` 、 `patch_orders_table` 开始 |
| [scripts/install_deps.py](scripts/install_deps.py) | 提供运行、构建或部署辅助。可从 `main` 开始 |
| [scripts/test_db.py](scripts/test_db.py) | 提供运行、构建或部署辅助。可从 `main` 开始 |
| [scripts/test_db_connection.py](scripts/test_db_connection.py) | 提供运行、构建或部署辅助。可从 `test` 开始 |
| [scripts/update_agents.py](scripts/update_agents.py) | 提供运行、构建或部署辅助。可从 `main` 开始 |

本页列出 46 个可阅读的项目文件，以及 0 个第三方或生成文件。
