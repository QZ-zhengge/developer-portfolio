# 饥荒专服监控与暂停工具 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [deploy/a2s_check.py](deploy/a2s_check.py) | 状态探测辅助。可从 `query` 、 `parse` 、 `rd_str` 开始 |
| [monitor/dst_monitor.py](monitor/dst_monitor.py) | 日志跟踪、状态刷新与 HTTP/SSE。可从 `scroll` 、 `setBadge` 、 `fmtUptime` 、 `apply` 开始 |
| [monitor/install_monitor.sh](monitor/install_monitor.sh) | 提供运行、构建或部署辅助 |
| [monitor/mods/autopause/modinfo.lua](monitor/mods/autopause/modinfo.lua) | 该目录下的业务实现或工具代码 |
| [monitor/mods/autopause/modmain.lua](monitor/mods/autopause/modmain.lua) | 游戏内自动暂停逻辑 |
| [monitor/mods/manualpause/modmain.lua](monitor/mods/manualpause/modmain.lua) | 手动暂停联动 |
| [monitor/pause_ctl.sh](monitor/pause_ctl.sh) | 提供运行、构建或部署辅助 |

本页列出 7 个可阅读的项目文件，以及 0 个第三方或生成文件。
