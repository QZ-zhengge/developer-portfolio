# Windows C++ AI 聊天试验

保存 Windows 原生客户端的工程、消息入口和资源，体现桌面 UI 技术探索。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [AIchat_cpp.cpp](AIchat_cpp.cpp) | Win32 应用入口与消息 |
| [AIchat_cpp.rc](AIchat_cpp.rc) | 界面资源 |
| [AIchat_cpp.vcxproj](AIchat_cpp.vcxproj) | 项目配置 |
| [AIchat_cpp.slnx](AIchat_cpp.slnx) | 解决方案 |

## 一条业务链路

从 Windows 入口看窗口创建和消息分发，再看 .rc 资源。当前可核实的是桌面工程骨架，模型接入以实际源码为准。

## 运行与验证

在 Visual Studio 中打开解决方案并选本机工具集。作为桌面技术原型，未验证实际模型交互。

## 面试可能会问

**Win32 和跨端壳如何选？**

原生方案可直接使用窗口消息和系统资源，跨端方案更便于复用界面。取决于系统能力和团队维护成本。

**如果加入模型流式输出怎么设计？**

将网络请求放到工作线程或异步任务，UI 线程接收增量结果并处理取消。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
