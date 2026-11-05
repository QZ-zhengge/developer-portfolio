# Windows 硬件温度监控 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [backend/app.py](backend/app.py) | Flask、温度读取与统计。可从 `get_temperatures_lhm` 、 `_walk_lhm` 、 `get_temperatures` 、 `_get_cpu_percent` 开始 |
| [frontend/index.html](frontend/index.html) | 状态界面 |
| [start.bat](start.bat) | 本地启动辅助 |

本页列出 3 个可阅读的项目文件，以及 0 个第三方或生成文件。
