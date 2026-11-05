# 饥荒专服监控与暂停工具

给专服提供网页状态、日志和无人暂停能力。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [monitor/dst_monitor.py](monitor/dst_monitor.py) | 日志跟踪、状态刷新与 HTTP/SSE |
| [monitor/mods/autopause/modmain.lua](monitor/mods/autopause/modmain.lua) | 游戏内自动暂停逻辑 |
| [monitor/mods/manualpause/modmain.lua](monitor/mods/manualpause/modmain.lua) | 手动暂停联动 |
| [deploy/a2s_check.py](deploy/a2s_check.py) | 状态探测辅助 |
| [部署文档.md](%E9%83%A8%E7%BD%B2%E6%96%87%E6%A1%A3.md) | 部署参考 |

## 一条业务链路

Python 端观察日志与进程，将状态变化通过 SSE 送到页面。暂停相关状态由监控脚本和游戏内 Mod 协作处理，可沿 watch_log、watch_status 与 Handler 阅读。

## 运行与验证

配置自有 DST 实例、日志路径与监控访问方式，再加载 Lua Mod。原现场登录和部署文件未纳入，Python 脚本已做语法检查。

## 面试可能会问

**SSE 为什么适合这里？**

服务端主要单向推送状态和日志，浏览器 EventSource 可以保持一条 HTTP 流并自动重连。

**日志轮转后如何继续监控？**

查看 newest_log_file 和 watch_log 的切换逻辑，再用轮转、空日志、重启三个场景验证数据衔接。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
