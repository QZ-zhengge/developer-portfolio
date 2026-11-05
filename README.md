# 开发项目作品集 · Developer Portfolio

面向求职展示的个人开发项目集合，覆盖 Windows 桌面应用、Go 网络服务、AI 训练、业务全栈开发和 Android。各工程按原有技术栈独立构建，目录中的说明可作为代码阅读入口。

## 代表项目

| 项目 | 技术与实现 | 代码入口 |
| --- | --- | --- |
| **CueMix** | Go、Wails、Vue。将伴奏与耳返分到左右声道，包含人声分离、节拍器、提示语和音频导出 | [工程](featured/cuemix/) · [使用说明](featured/cuemix/README.md) · [音频分离](featured/cuemix/internal/separate/) |
| **Windows 取色器** | C++、Win32、Visual Studio。桌面取色及颜色读取 | [C++ 入口](featured/windows-color-picker/main.cpp) · [VS 工程](featured/windows-color-picker/) |
| **NAT Tunnel** | Go。客户端、服务端、转发协议和浏览器管理界面 | [架构说明](featured/nat-tunnel/README.md) · [协议](featured/nat-tunnel/internal/common/) |
| **饥荒服务端工具** | Python、Lua、Shell。用 SSE 推送状态与日志，提供无人时自动暂停的服务端 Mod | [监控入口](featured/dst-server-toolkit/monitor/dst_monitor.py) · [Mod](featured/dst-server-toolkit/monitor/mods/autopause/) |
| **ColorMate 训练** | Python、CLIP、LoRA。训练文本到配色的检索表示，包含训练入口和迁移说明 | [训练脚本](featured/colormate-training/scripts/train_lora.py) · [训练手册](featured/colormate-training/TRAINING.md) |

## 业务项目

| 项目 | 代码结构 |
| --- | --- |
| [红途职引](applications/htzy/) | C++/Vue v2 主线，包含岗位、简历、AI 面试和管理模块；另存 Python、C++ 旧站及 Android 历史实现 |
| [随行 · 文旅数字人](applications/tourism-avatar/) | 游客 API、管理 API 和 Vue 管理前端，以及 UniApp、Kotlin/Compose 和 Android H5 外壳 |
| [动融配对平台](applications/matchmaking-platform/) | FastAPI 版本、Crow/C++ 重写与早期门户，覆盖用户与后台、订单和数据库接口 |
| [简历与文档分析](applications/document-ai/) | Flask 应用，包含简历分析、AIGC 检测、迁移与测试；附 SoftCup 早期实现 |
| [DoEverything](applications/do-everything/) | Flutter 与 Python，整合 AI 配置、聊天、文件和身份入口 |
| [健步行](applications/wechtweb/) · [StepX](applications/stepx/) | 微信步数、活动、排行与地图打卡，分别采用 Express/MySQL 和微信云开发 |

## 开发工具与实验

[Project Controller](tools/project-controller/) 用 WinForms 和 PowerShell 编排本地项目。其余工具包括 [SSH Connector](tools/ssh-connector/)、[文件分发](tools/file-download/)、[温度监控](tools/temperature-monitor/)、[WebFiles](tools/webfiles/)、[MBTI 问卷](tools/mbti-quiz/) 与 AI 聊天试验。另有 [WinForms 实验](experiments/winforms/) 与 [立创 EDA 设计](hardware/lceda-design/)。

## 面试讲解

[打开作品集展示与面试指南](docs/INTERVIEW.md)。指南包含 60 秒开场、按岗位选项目、五分钟代码演示及 HR 常见提问。每个项目的中文 README 均有独立问答和逐文件代码索引。

## 构建与归档说明

- [项目索引及版本关系](docs/PROJECTS.md) 记录各目录的归类和主版本选择。
- [运行与验证说明](docs/VERIFICATION.md) 列出了代表项目的入口、验证结果及本地前置条件。
- 含外部服务的项目需要自行填写配置示例，准备数据库、模型或对应 SDK。示例地址 `192.0.2.1` 及 `CHANGE_ME` 均需按本地环境配置。
- `legacy/` 保存有独有实现或实质差异的本地快照。原项目各自的 Git 历史保留在原位置，作品集以审查后的源码快照建立提交。
