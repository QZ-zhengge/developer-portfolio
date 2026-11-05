# 项目索引与版本关系

## 本地主版本

| 项目 | 展示入口 | 历史版本处理 |
| --- | --- | --- |
| 红途职引 | [HTZY v2](../applications/htzy/v2/) | 工作区的旧 C++ 站、Python 面试服务及有独有文件的历史端归入 legacy |
| 软件杯文旅数字人 | [游客 API](../applications/tourism-avatar/visitor-api/)、[管理 API](../applications/tourism-avatar/admin-api/)、[管理前端](../applications/tourism-avatar/admin-web/) | 测试目录中的差异版按 legacy 保存，下载服务与 UniApp 的同内容副本合并归类 |
| 动融配对平台 | [FastAPI 主目录](../applications/matchmaking-platform/python/) | C++ 重写独立保留，有不同本地改动的 Python 副本和双门户旧版归入 legacy |
| Project Controller | [WinForms 主目录](../tools/project-controller/) | 以个人工具中的当前本地版本为准 |

## 目录

| 目录 | 内容 |
| --- | --- |
| [featured/cuemix](../featured/cuemix/) | Wails、Go、Vue 耳返排练和双声道混音 |
| [featured/windows-color-picker](../featured/windows-color-picker/) | Windows C++ 取色工具 |
| [featured/nat-tunnel](../featured/nat-tunnel/) | Go 内网穿透服务端、客户端和协议 |
| [featured/dst-server-toolkit](../featured/dst-server-toolkit/) | 饥荒服务器监控、暂停 Mod 与部署辅助 |
| [featured/colormate-training](../featured/colormate-training/) | CLIP LoRA 配色推荐训练 |
| [applications/htzy/v2](../applications/htzy/v2/) | 红途职引当前本地 C++/Vue 主版本 |
| [applications/htzy/legacy/ai-interview](../applications/htzy/legacy/ai-interview/) | 红途职引 Python 面试历史版 |
| [applications/htzy/legacy/cpp-web](../applications/htzy/legacy/cpp-web/) | 红途职引 C++ 网站历史版 |
| [applications/htzy/legacy/android](../applications/htzy/legacy/android/) | 红途职引原生 Android 历史客户端 |
| [applications/htzy/legacy/ai-proxy](../applications/htzy/legacy/ai-proxy/) | 红途职引 Python AI 代理 |
| [applications/htzy/legacy/native-experiment](../applications/htzy/legacy/native-experiment/) | 红途职引 C++ 客户端试验 |
| [applications/htzy/legacy/web-workcopy](../applications/htzy/legacy/web-workcopy/) | 红途职引旧网站工作副本 |
| [applications/tourism-avatar/visitor-api](../applications/tourism-avatar/visitor-api/) | 景区数字人游客 API 本地主版本 |
| [applications/tourism-avatar/admin-api](../applications/tourism-avatar/admin-api/) | 景区内容、对话和数字人管理 API 本地主版本 |
| [applications/tourism-avatar/download-service](../applications/tourism-avatar/download-service/) | 软件下载服务 |
| [applications/tourism-avatar/admin-web](../applications/tourism-avatar/admin-web/) | 景区 Vue 管理端本地主版本 |
| [applications/tourism-avatar/android](../applications/tourism-avatar/android/) | Kotlin/Compose 文旅应用 |
| [applications/tourism-avatar/uniapp](../applications/tourism-avatar/uniapp/) | 随行 UniApp 主目录 |
| [applications/tourism-avatar/android-shell](../applications/tourism-avatar/android-shell/) | Android H5 与数字人悬浮窗 |
| [applications/tourism-avatar/legacy/uniapp-variant](../applications/tourism-avatar/legacy/uniapp-variant/) | 随行 UniApp 历史工作副本 |
| [applications/tourism-avatar/legacy/test-visitor-api](../applications/tourism-avatar/legacy/test-visitor-api/) | 游客 API 测试目录快照 |
| [applications/tourism-avatar/legacy/test-admin-api](../applications/tourism-avatar/legacy/test-admin-api/) | 管理 API 测试目录快照 |
| [applications/tourism-avatar/legacy/test-admin-web](../applications/tourism-avatar/legacy/test-admin-web/) | 管理 Web 测试目录快照 |
| [applications/matchmaking-platform/python](../applications/matchmaking-platform/python/) | 动融配对平台 FastAPI 本地主版本 |
| [applications/matchmaking-platform/cpp](../applications/matchmaking-platform/cpp/) | Crow/CMake 重写 |
| [applications/matchmaking-platform/legacy/python-workcopy](../applications/matchmaking-platform/legacy/python-workcopy/) | Python 重构的另一个工作快照 |
| [applications/matchmaking-platform/legacy/split-portals](../applications/matchmaking-platform/legacy/split-portals/) | 拆分的用户与管理门户 |
| [applications/document-ai](../applications/document-ai/) | Flask 简历优化与文档 AIGC 检测 |
| [applications/document-ai/legacy/softcup](../applications/document-ai/legacy/softcup/) | 文本分析服务和早期登录原型 |
| [applications/do-everything](../applications/do-everything/) | Flutter 与 Python 多工具客户端 |
| [applications/stepx](../applications/stepx/) | 微信云开发步数和活动应用 |
| [applications/wechtweb](../applications/wechtweb/) | 微信小程序与 Express/MySQL 健步行 |
| [tools/project-controller](../tools/project-controller/) | WinForms 本地多项目编排与 PowerShell 面板 |
| [tools/ai-chat-uniapp](../tools/ai-chat-uniapp/) | UniApp AI 聊天试验 |
| [tools/ai-chat-cpp](../tools/ai-chat-cpp/) | Windows 原生 C++ AI 聊天试验 |
| [tools/file-download](../tools/file-download/) | WinForms HTTP 文件分发 |
| [tools/mbti-quiz](../tools/mbti-quiz/) | Python 与网页问卷 |
| [tools/ssh-connector](../tools/ssh-connector/) | Tauri、Rust 和 Vue SSH 工具 |
| [tools/temperature-monitor](../tools/temperature-monitor/) | 硬件温度采集与 Web 监控 |
| [tools/webfiles](../tools/webfiles/) | FastAPI 私有文件服务 |
| [experiments/winforms](../experiments/winforms/) | WinForms 窗体试验 |
| [hardware/lceda-design](../hardware/lceda-design/) | 立创 EDA 设计文件 |

## 历史目录复查后的取舍

- 软件杯部署文档与 Word、演示文件、赛事材料、测试附件和 ZIP 备份仍保存在原资料目录。仓库保留项目中已有的代码说明和脱敏配置示例。
- 软件杯的同内容下载站、UniApp 测试目录副本以及重复的红途职引旧目录按主版本归组。其余可识别差异版本保留独立源码快照。
- draw.io、HBuilderX、FRP 等第三方发行包与依赖不进入作品集。空的 FRP 租用、GoGame 和云盘试验占位目录没有独立源码，云盘实现位于 WebFiles。
- 本机数据、服务运行配置、上传和用户文件、系统恢复凭据、真实数据库行数据、服务联调脚本及打包二进制保留在原位置。展现功能的项目源代码、构建文件和可复用静态资源进入作品集。
