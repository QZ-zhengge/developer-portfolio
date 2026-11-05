# 动融配对平台 C++ 重写 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [CMakeLists.txt](CMakeLists.txt) | 构建声明 |
| [build.bat](build.bat) | 配置构建、应用启动或环境参数 |
| [frontend/admin_app/index.html](frontend/admin_app/index.html) | 应用或子模块入口 |
| [frontend/public/agreement.html](frontend/public/agreement.html) | 定义界面结构与交互 |
| [frontend/public/welcome.html](frontend/public/welcome.html) | 定义界面结构与交互 |
| [frontend/user_app/index.html](frontend/user_app/index.html) | 应用或子模块入口 |
| [include/apps/admin_app/router.h](include/apps/admin_app/router.h) | 该目录下的业务实现或工具代码 |
| [include/apps/admin_app/service.h](include/apps/admin_app/service.h) | 实现服务层逻辑或外部资源调用 |
| [include/apps/user_app/router.h](include/apps/user_app/router.h) | 该目录下的业务实现或工具代码 |
| [include/apps/user_app/service.h](include/apps/user_app/service.h) | 实现服务层逻辑或外部资源调用 |
| [include/apps/web_app/router.h](include/apps/web_app/router.h) | 该目录下的业务实现或工具代码 |
| [include/core/config.h](include/core/config.h) | 配置构建、应用启动或环境参数。可从 `HardcodedAdmin` 开始 |
| [include/core/database.h](include/core/database.h) | 处理存储连接、表结构或数据迁移。可从 `st_mysql` 、 `st_mysql_res` 、 `DatabasePool` 、 `DatabaseConnection` 开始 |
| [include/core/exceptions.h](include/core/exceptions.h) | 该目录下的业务实现或工具代码。可从 `AppException` 、 `UnauthorizedException` 、 `InvalidTokenException` 、 `AdminPasswordException` 开始 |
| [include/core/security.h](include/core/security.h) | 该目录下的业务实现或工具代码 |
| [include/core/sms.h](include/core/sms.h) | 该目录下的业务实现或工具代码 |
| [src/apps/CMakeLists.txt](src/apps/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [src/apps/admin_app/router.cpp](src/apps/admin_app/router.cpp) | 该目录下的业务实现或工具代码 |
| [src/apps/admin_app/service.cpp](src/apps/admin_app/service.cpp) | 实现服务层逻辑或外部资源调用 |
| [src/apps/user_app/router.cpp](src/apps/user_app/router.cpp) | 该目录下的业务实现或工具代码 |
| [src/apps/user_app/service.cpp](src/apps/user_app/service.cpp) | 实现服务层逻辑或外部资源调用 |
| [src/apps/web_app/router.cpp](src/apps/web_app/router.cpp) | 该目录下的业务实现或工具代码 |
| [src/core/CMakeLists.txt](src/core/CMakeLists.txt) | 该目录下的业务实现或工具代码 |
| [src/core/config.cpp](src/core/config.cpp) | 配置构建、应用启动或环境参数 |
| [src/core/database.cpp](src/core/database.cpp) | 数据库接入。可从 `DatabasePool` 开始 |
| [src/core/exceptions.cpp](src/core/exceptions.cpp) | 该目录下的业务实现或工具代码 |
| [src/core/security.cpp](src/core/security.cpp) | 该目录下的业务实现或工具代码 |
| [src/core/sms.cpp](src/core/sms.cpp) | 该目录下的业务实现或工具代码。可从 `curl_slist` 开始 |
| [src/core/uuid_util.cpp](src/core/uuid_util.cpp) | 该目录下的业务实现或工具代码 |
| [src/core/uuid_util.h](src/core/uuid_util.h) | 该目录下的业务实现或工具代码 |
| [src/main.cpp](src/main.cpp) | 启动和装配。可从 `stat` 开始 |

本页列出 31 个可阅读的项目文件，以及 0 个第三方或生成文件。
