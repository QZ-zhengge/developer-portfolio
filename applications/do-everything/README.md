# DoEverything 多工具客户端

把 AI 设置、对话和文件管理放在同一个 Flutter 界面中，配有 Python 后端。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [frontend/lib/main.dart](frontend/lib/main.dart) | Flutter 入口 |
| [frontend/lib/api_client.dart](frontend/lib/api_client.dart) | 接口客户端 |
| [frontend/lib/screens](frontend/lib/screens) | 页面模块 |
| [backend/app/main.py](backend/app/main.py) | 后端装配 |
| [backend/app/routers](backend/app/routers) | 账号、文件和 AI 配置路由 |

## 一条业务链路

Flutter 界面通过 API 客户端访问后端。文件、登录和配置分别由不同路由处理，前端状态与页面位于 lib。

## 运行与验证

后端按 requirements.txt 安装依赖并运行 run.py，前端在 frontend 执行 flutter pub get，再用 flutter run 启动所需平台。完整联调待验证。

## 面试可能会问

**为什么用 Flutter？**

多个平台可共享界面与状态层，文件选择、系统权限等仍需验证平台差异。

**配置和会话状态怎么组织？**

指出 API 客户端、页面和 store 的分工，再讨论凭据存储与会话清理的边界。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
