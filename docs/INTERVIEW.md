# 作品集展示与面试指南

这份指南按两种听众组织。HR 通常先了解你做了什么、解决了谁的问题、能展示什么结果。技术面试官会沿着你提到的模块追问设计、实现、验证和限制。每个项目的 README 都有可点击的代码入口和两道项目专属追问。

## 60 秒开场

> 我把项目按桌面工具、网络服务、AI 和业务系统整理在一个作品集。可以先看 CueMix，它把伴奏与排练提示送入不同声道。然后看 Go 写的内网穿透，它体现了我对协议、连接与转发的处理。业务系统里，我会选红途职引或文旅数字人，从界面操作讲到后端接口和数据。我在每个项目里也标出了可运行条件和这次做过的验证。

把这段改成自己的话。需要说明个人负责范围时，直接指向你亲自实现或调试的代码。若曾协作，讲清你的部分、接口分工与交接。指标、用户量和上线情况只使用你能拿出证据的数字。

## 不同岗位怎么选项目

| 岗位 | 主讲 | 备用 | 建议打开的证据 |
| --- | --- | --- | --- |
| Go / 后端 | [NAT Tunnel](https://github.com/QZ-zhengge/nat-tunnel/blob/main/README.md) | [文旅游客 API](https://github.com/QZ-zhengge/tourism-avatar/blob/main/visitor-api/README.md)、[饥荒运维](https://github.com/QZ-zhengge/dst-server-toolkit/blob/main/README.md) | 协议帧与心跳、FastAPI 路由、SSE 状态处理 |
| C++ / 桌面 | [红途职引 v2](https://github.com/QZ-zhengge/htzy/blob/main/v2/README.md) | [取色器](https://github.com/QZ-zhengge/windows-color-picker/blob/main/README.md)、[CueMix](https://github.com/QZ-zhengge/cuemix/blob/main/README.md) | CMake 与模块划分、Win32 消息路径、桌面端的音频任务编排 |
| 前端 / 全栈 | [文旅管理 Web](https://github.com/QZ-zhengge/tourism-avatar/blob/main/admin-web/README.md) | [红途职引 v2](https://github.com/QZ-zhengge/htzy/blob/main/v2/README.md)、[WebFiles](https://github.com/QZ-zhengge/webfiles/blob/main/README.md) | 一个实际页面、接口封装、服务端鉴权和异常反馈 |
| Android | [随行原生 Android](https://github.com/QZ-zhengge/tourism-avatar/blob/main/android/README.md) | [Android H5 外壳](https://github.com/QZ-zhengge/tourism-avatar/blob/main/android-shell/README.md)、[随行 UniApp](https://github.com/QZ-zhengge/tourism-avatar/blob/main/uniapp/README.md) | Compose 页面、HTTP 与 WebSocket 分工、权限与生命周期 |
| AI 应用 | [ColorMate](https://github.com/QZ-zhengge/colormate-training/blob/main/README.md) | [文档分析](https://github.com/QZ-zhengge/document-ai/blob/main/README.md)、[CueMix](https://github.com/QZ-zhengge/cuemix/blob/main/README.md) | 数据和训练入口、外部模型服务边界、传统 DSP 的验证方法 |

## 五分钟代码演示

1. **先给结果，约 30 秒。** 打开能运行的界面，或使用你事先录制的操作。说明输入、用户操作与输出。
2. **讲清一条链路，约 2 分钟。** 从 README 的第一个入口跳进代码，选一个函数或路由，沿调用走到核心逻辑，再回到结果。
3. **讲一次具体取舍，约 1 分钟。** 例如 SSE 用于单向状态推送，实时语音用 WebSocket。说明是由什么需求决定的。
4. **说明怎么验证，约 1 分钟。** 展示测试命令、日志、样例输出，或讲一个确实修过的失败路径。
5. **收尾留一个问题，约 30 秒。** 指出可验证的后续改进。比如对 NAT Tunnel 做重连和端口回收测试，对 ColorMate 做独立色板切分评测。

## HR 可能会问

**哪个项目最能代表你？**  
先选岗位对应的一项，用“面向谁、解决什么、我实现了哪个关键模块、今天能展示什么”回答。CueMix 可以讲排练流程和声道分工，后端岗位可以讲 NAT Tunnel 从建立连接到转发的全过程。

**这些项目都是你做的吗？**  
按实际负责范围回答。直接打开你最熟悉的文件，说明它和前后模块的接口。框架、SDK、模型权重和生成代码按其来源介绍。

**哪个已经可以运行，哪个还在做？**  
用实际验证记录回答。NAT Tunnel 整理版通过 Go 编译和静态检查，真实隧道尚未做现场连通性验证。CueMix 有原目录交付产物，当前归档验证了 NCM 模块。若展示历史快照，说明它用于比较版本。

**遇到过什么最难的问题？**  
选你记得细节的真实案例。可以从 [StepX 真机修复记录](https://github.com/QZ-zhengge/stepx/blob/main/ARTIFACT-2026-04-22-bugfix.md) 复习地图点击、登录和步数同步。讲清现象、复现、定位证据、修改点和如何避免复发。

**为什么项目分这么多目录？**  
首页选了五项代表作。业务应用按主版本展示，有差异的工作副本放到历史目录。这能让面试官快速看到当前实现，同时保留演进上下文。

**没有线上数据，怎么证明项目有价值？**  
给一个可复现的演示场景，并说明观察指标。例如耳返演示检查左右声道，网络服务演示检查请求能否被转发和断线后是否恢复。只有完成实测后再给具体数值。

## 技术面试追问路线

- **后端链路**。从路由说明数据验证、鉴权、服务层、存储和返回值。被问到失败时，分别考虑上游超时、数据库失败、重复请求和部分成功。
- **并发与生命周期**。NAT Tunnel 的心跳、Project Controller 的子进程、Android 语音的 WebSocket 都适合讨论启动、取消、退出、资源回收和重试。
- **数据与评估**。ColorMate 可讲训练输入、向量、数据切分与评估，文档分析可讲样本、误报和数据权限。把实际测到的结果与拟做实验分开。
- **架构迁移**。红途职引旧版到 v2、动融 Python 到 C++、健步行自建后端与 StepX 云函数都可做对照。先说明要保持的业务行为，再讲新实现的成本和验证。

## 项目级题库

从 [项目索引](PROJECTS.md) 进入任意目录的中文 README。每篇 README 都包含业务链路、构建条件和两道针对实现的追问，逐文件索引提供可点击的源码定位。
