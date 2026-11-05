# WinForms 窗体试验

用于学习 C# Windows 桌面程序的启动、窗体布局和事件组织。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [Program.cs](Program.cs) | 程序入口 |
| [Form1.cs](Form1.cs) | 窗体行为 |
| [Form1.Designer.cs](Form1.Designer.cs) | 设计器生成布局 |
| [Form1.resx](Form1.resx) | 资源 |
| [WindowsFormsApp_try.slnx](WindowsFormsApp_try.slnx) | 解决方案 |

## 一条业务链路

启动入口打开 Form1，布局与资源由设计器文件维护，用户事件和自定义代码放在窗体行为文件中。

## 运行与验证

在 Visual Studio 中打开解决方案，恢复桌面开发环境后启动。该目录为学习试验。

## 面试可能会问

**为什么窗体代码分两个文件？**

partial class 允许设计器和手写逻辑分别维护同一个类型。

**事件太多如何维护？**

把业务状态和外部调用提取到单独类，窗体集中处理输入和反馈。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
