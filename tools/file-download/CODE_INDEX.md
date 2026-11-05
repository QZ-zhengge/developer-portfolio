# Windows HTTP 文件分发工具 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [FileInfoItem.cs](FileInfoItem.cs) | 文件信息模型。可从 `FileInfoItem` 开始 |
| [Form1.cs](Form1.cs) | 操作界面 |
| [HttpFileServer.cs](HttpFileServer.cs) | 监听、文件映射和下载响应。可从 `ServerEventArgs` 、 `HttpFileServer` 开始 |
| [Program.cs](Program.cs) | 应用或子模块入口。可从 `Program` 开始 |
| [Properties/AssemblyInfo.cs](Properties/AssemblyInfo.cs) | 该目录下的业务实现或工具代码 |
| [PublicIPHelper.cs](PublicIPHelper.cs) | 地址辅助。可从 `PublicIPHelper` 开始 |

## 第三方、框架及设计器文件

这些文件主要由上游依赖、构建框架或设计器提供。面试讲解可从它们如何支撑项目入手。

- [Form1.Designer.cs](Form1.Designer.cs)
- [Properties/Resources.Designer.cs](Properties/Resources.Designer.cs)
- [Properties/Settings.Designer.cs](Properties/Settings.Designer.cs)

本页列出 6 个可阅读的项目文件，以及 3 个第三方或生成文件。
