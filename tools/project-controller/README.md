# Project Controller 项目编排器

在 WinForms 中统一启动和管理本地项目，把 PowerShell 输出展示在项目面板。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [Program.cs](Program.cs) | 桌面入口 |
| [Forms/MainForm.cs](Forms/MainForm.cs) | 主窗体与项目标签 |
| [Services/ProjectManager.cs](Services/ProjectManager.cs) | 项目生命周期 |
| [Services/PowerShellRunner.cs](Services/PowerShellRunner.cs) | 进程和输出事件 |
| [Services/WebServer.cs](Services/WebServer.cs) | 状态页面 |
| [Models](Models) | 项目与命令模型 |

## 一条业务链路

项目标签触发命令，管理器驱动 PowerShell 子进程，标准输出和错误事件再更新 UI。演示可使用自建脚本模拟持续输出和退出。

## 运行与验证

用带桌面开发组件的 Visual Studio 打开 Project_Controller.slnx，恢复项目依赖后构建。先用临时目录与无副作用的命令验证。

## 面试可能会问

**如何避免长命令卡住窗体？**

进程输出通过事件读取，UI 更新切换到窗体线程。还需处理停止、退出和销毁竞态。

**停止任务会不会留下子进程？**

从 Stop 与 Dispose 阅读实际终止顺序，验证普通退出、超时退出和启动子进程三种情况。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
