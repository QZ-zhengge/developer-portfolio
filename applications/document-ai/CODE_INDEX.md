# 简历优化与文档分析平台 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [Dockerfile](Dockerfile) | 该目录下的业务实现或工具代码 |
| [app/__init__.py](app/__init__.py) | 该目录下的业务实现或工具代码。可从 `create_app` 、 `_register_blueprints` 、 `_register_error_handlers` 、 `not_found_error` 开始 |
| [app/models/__init__.py](app/models/__init__.py) | 定义接口或业务数据结构 |
| [app/models/paper.py](app/models/paper.py) | 定义接口或业务数据结构。可从 `PaperAnalysis` 、 `__init__` 、 `mark_completed` 、 `mark_failed` 开始 |
| [app/models/resume.py](app/models/resume.py) | 定义接口或业务数据结构。可从 `ResumeAnalysis` 、 `__init__` 、 `mark_completed` 、 `mark_failed` 开始 |
| [app/models/user.py](app/models/user.py) | 定义接口或业务数据结构。可从 `User` 、 `__init__` 、 `set_password` 、 `check_password` 开始 |
| [app/routes/__init__.py](app/routes/__init__.py) | 该目录下的业务实现或工具代码 |
| [app/routes/admin.py](app/routes/admin.py) | 该目录下的业务实现或工具代码。可从 `admin_required` 、 `decorated_function` 、 `dashboard` 、 `users` 开始 |
| [app/routes/api.py](app/routes/api.py) | 该目录下的业务实现或工具代码。可从 `api_response` 、 `handle_error` 、 `get_resume_service` 、 `get_paper_service` 开始 |
| [app/routes/auth.py](app/routes/auth.py) | 该目录下的业务实现或工具代码。可从 `register` 、 `login` 、 `logout` 、 `profile` 开始 |
| [app/routes/main.py](app/routes/main.py) | 应用或子模块入口。可从 `get_resume_service` 、 `get_paper_service` 、 `index` 、 `dashboard` 开始 |
| [app/routes/paper.py](app/routes/paper.py) | 论文流程。可从 `get_paper_service` 、 `index` 、 `upload` 、 `process` 开始 |
| [app/routes/resume.py](app/routes/resume.py) | 简历流程。可从 `get_resume_service` 、 `index` 、 `upload` 、 `process` 开始 |
| [app/services/__init__.py](app/services/__init__.py) | 实现服务层逻辑或外部资源调用 |
| [app/services/ai_service.py](app/services/ai_service.py) | 模型调用。可从 `AIService` 、 `__init__` 、 `_ensure_init` 、 `_call_api` 开始 |
| [app/services/paper_service.py](app/services/paper_service.py) | 实现服务层逻辑或外部资源调用。可从 `PaperService` 、 `__init__` 、 `_get_ai_service` 、 `get_user_analyses` 开始 |
| [app/services/resume_service.py](app/services/resume_service.py) | 实现服务层逻辑或外部资源调用。可从 `ResumeService` 、 `__init__` 、 `_get_ai_service` 、 `get_user_analyses` 开始 |
| [app/templates/admin/base.html](app/templates/admin/base.html) | 实现页面、组件或用户交互 |
| [app/templates/admin/dashboard.html](app/templates/admin/dashboard.html) | 实现页面、组件或用户交互 |
| [app/templates/admin/papers.html](app/templates/admin/papers.html) | 实现页面、组件或用户交互 |
| [app/templates/admin/resumes.html](app/templates/admin/resumes.html) | 实现页面、组件或用户交互 |
| [app/templates/admin/system.html](app/templates/admin/system.html) | 实现页面、组件或用户交互 |
| [app/templates/admin/users.html](app/templates/admin/users.html) | 实现页面、组件或用户交互 |
| [app/templates/auth/login.html](app/templates/auth/login.html) | 实现页面、组件或用户交互 |
| [app/templates/auth/profile.html](app/templates/auth/profile.html) | 实现页面、组件或用户交互 |
| [app/templates/auth/register.html](app/templates/auth/register.html) | 实现页面、组件或用户交互 |
| [app/templates/base.html](app/templates/base.html) | 实现页面、组件或用户交互 |
| [app/templates/errors/403.html](app/templates/errors/403.html) | 实现页面、组件或用户交互 |
| [app/templates/errors/404.html](app/templates/errors/404.html) | 实现页面、组件或用户交互 |
| [app/templates/errors/500.html](app/templates/errors/500.html) | 实现页面、组件或用户交互 |
| [app/templates/main/about.html](app/templates/main/about.html) | 实现页面、组件或用户交互 |
| [app/templates/main/api_docs.html](app/templates/main/api_docs.html) | 实现页面、组件或用户交互 |
| [app/templates/main/dashboard.html](app/templates/main/dashboard.html) | 实现页面、组件或用户交互 |
| [app/templates/main/index.html](app/templates/main/index.html) | 实现页面、组件或用户交互 |
| [app/templates/paper/detail.html](app/templates/paper/detail.html) | 实现页面、组件或用户交互 |
| [app/templates/paper/index.html](app/templates/paper/index.html) | 实现页面、组件或用户交互 |
| [app/templates/paper/upload.html](app/templates/paper/upload.html) | 实现页面、组件或用户交互 |
| [app/templates/resume/detail.html](app/templates/resume/detail.html) | 实现页面、组件或用户交互 |
| [app/templates/resume/index.html](app/templates/resume/index.html) | 实现页面、组件或用户交互 |
| [app/templates/resume/upload.html](app/templates/resume/upload.html) | 实现页面、组件或用户交互 |
| [app/utils/__init__.py](app/utils/__init__.py) | 该目录下的业务实现或工具代码 |
| [app/utils/file_handler.py](app/utils/file_handler.py) | 文件读写与解析。可从 `FileHandler` 、 `allowed_file` 、 `generate_unique_filename` 、 `save_file` 开始 |
| [app/utils/logger.py](app/utils/logger.py) | 该目录下的业务实现或工具代码。可从 `RequestFormatter` 、 `format` 、 `setup_logging` 、 `get_logger` 开始 |
| [app/utils/validators.py](app/utils/validators.py) | 该目录下的业务实现或工具代码。可从 `validate_username` 、 `validate_email` 、 `validate_password` 、 `validate_file_size` 开始 |
| [config.py](config.py) | 配置构建、应用启动或环境参数。可从 `Config` 、 `DevelopmentConfig` 、 `ProductionConfig` 、 `TestingConfig` 开始 |
| [deploy.ps1](deploy.ps1) | 提供运行、构建或部署辅助 |
| [deploy.sh](deploy.sh) | 提供运行、构建或部署辅助 |
| [manage.py](manage.py) | 该目录下的业务实现或工具代码。可从 `init_database` 、 `create_admin_user` 、 `reset_database` 、 `show_stats` 开始 |
| [run.py](run.py) | 应用启动。可从 `make_shell_context` 、 `init_db` 、 `create_admin` 开始 |
| [setup.py](setup.py) | 该目录下的业务实现或工具代码 |
| [src/main.py](src/main.py) | 应用或子模块入口。可从 `main` 开始 |
| [test_app.py](test_app.py) | 验证功能或回归场景。可从 `TestConfig` 、 `BasicTests` 、 `setUp` 、 `tearDown` 开始 |
| [tests/__init__.py](tests/__init__.py) | 该目录下的业务实现或工具代码 |

本页列出 53 个可阅读的项目文件，以及 0 个第三方或生成文件。
