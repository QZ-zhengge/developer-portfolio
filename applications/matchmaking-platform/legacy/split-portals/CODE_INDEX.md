# 动融用户与管理门户历史版 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [admin_portal/main.py](admin_portal/main.py) | 管理服务。可从 `create_admin_token` 、 `verify_admin_token` 、 `AdminLogin` 、 `admin_login` 开始 |
| [admin_portal/static/index.html](admin_portal/static/index.html) | 应用或子模块入口 |
| [static/Welcome.html](static/Welcome.html) | 定义界面结构与交互 |
| [static/admin.html](static/admin.html) | 定义界面结构与交互 |
| [static/agreement.html](static/agreement.html) | 定义界面结构与交互 |
| [static/index.html](static/index.html) | 应用或子模块入口 |
| [static/script.js](static/script.js) | 该目录下的业务实现或工具代码。可从 `showMessage` 、 `delay` 、 `loadProvinces` 、 `showView` 开始 |
| [user_portal/auth.py](user_portal/auth.py) | 用户认证。可从 `hash_password` 、 `verify_password` 、 `create_access_token` 、 `decode_token` 开始 |
| [user_portal/config.py](user_portal/config.py) | 配置构建、应用启动或环境参数 |
| [user_portal/db.py](user_portal/db.py) | 数据库访问。可从 `init_db_pool` 、 `close_db_pool` 、 `get_pool` 、 `get_user_by_phone` 开始 |
| [user_portal/main.py](user_portal/main.py) | 用户服务。可从 `lifespan` 、 `get_current_user` 、 `root` 、 `send_code` 开始 |
| [user_portal/models.py](user_portal/models.py) | 定义接口或业务数据结构。可从 `SendCodeRequest` 、 `LoginWithCodeRequest` 、 `Token` 、 `OrderCreate` 开始 |
| [user_portal/sms_config.py](user_portal/sms_config.py) | 该目录下的业务实现或工具代码 |
| [user_portal/static/index.html](user_portal/static/index.html) | 应用或子模块入口 |
| [user_portal/static/script.js](user_portal/static/script.js) | 该目录下的业务实现或工具代码。可从 `showMessage` 、 `delay` 、 `loadProvinces` 、 `showView` 开始 |

本页列出 15 个可阅读的项目文件，以及 0 个第三方或生成文件。
