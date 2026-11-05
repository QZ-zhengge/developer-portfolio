# Project Controller 项目编排器 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [Forms/CommandEditDialog.cs](Forms/CommandEditDialog.cs) | 该目录下的业务实现或工具代码。可从 `CommandEditDialog` 开始 |
| [Forms/CueTextBox.cs](Forms/CueTextBox.cs) | 该目录下的业务实现或工具代码。可从 `CueTextBox` 开始 |
| [Forms/MainForm.cs](Forms/MainForm.cs) | 主窗体与项目标签。可从 `MainForm` 、 `FlatMenuRenderer` 、 `FlatColorTable` 、 `FlatToolButton` 开始 |
| [Forms/ProjectEditDialog.cs](Forms/ProjectEditDialog.cs) | 该目录下的业务实现或工具代码。可从 `ProjectEditDialog` 开始 |
| [Forms/ProjectTab.cs](Forms/ProjectTab.cs) | 该目录下的业务实现或工具代码。可从 `ProjectTab` 、 `FlatButton` 开始 |
| [Models/CommandEntry.cs](Models/CommandEntry.cs) | 定义接口或业务数据结构。可从 `CommandEntry` 开始 |
| [Models/Project.cs](Models/Project.cs) | 定义接口或业务数据结构。可从 `Project` 开始 |
| [Models/ProjectStatus.cs](Models/ProjectStatus.cs) | 定义接口或业务数据结构。可从 `ProjectStatus` 、 `StatusSnapshot` 开始 |
| [Program.cs](Program.cs) | 桌面入口。可从 `Program` 开始 |
| [ProjectController_2/JSON.cs](ProjectController_2/JSON.cs) | 该目录下的业务实现或工具代码。可从 `JSON` 开始 |
| [ProjectController_2/MainForm.cs](ProjectController_2/MainForm.cs) | 该目录下的业务实现或工具代码 |
| [ProjectController_2/ProjectEdit.cs](ProjectController_2/ProjectEdit.cs) | 该目录下的业务实现或工具代码 |
| [ProjectController_2/ProjectInfo.cs](ProjectController_2/ProjectInfo.cs) | 该目录下的业务实现或工具代码。可从 `ProjectInfo` 开始 |
| [ProjectController_2/ProjectNew.cs](ProjectController_2/ProjectNew.cs) | 该目录下的业务实现或工具代码 |
| [ProjectController_2/StoreManager.cs](ProjectController_2/StoreManager.cs) | 该目录下的业务实现或工具代码。可从 `StoreManager` 开始 |
| [Properties/AssemblyInfo.cs](Properties/AssemblyInfo.cs) | 该目录下的业务实现或工具代码 |
| [Services/CommandStore.cs](Services/CommandStore.cs) | 管理本地状态、偏好或持久化。可从 `CommandStore` 开始 |
| [Services/PowerShellRunner.cs](Services/PowerShellRunner.cs) | 进程和输出事件。可从 `PowerShellRunner` 开始 |
| [Services/ProjectManager.cs](Services/ProjectManager.cs) | 项目生命周期。可从 `ProjectManager` 开始 |
| [Services/WebServer.cs](Services/WebServer.cs) | 状态页面。可从 `WebServer` 开始 |
| [preview.html](preview.html) | 定义界面结构与交互 |
| [web/app.js](web/app.js) | 应用或子模块入口。可从 `render` 、 `refresh` 开始 |
| [web/index.html](web/index.html) | 应用或子模块入口 |
| [web/style.css](web/style.css) | 定义界面样式与布局 |

## 第三方、框架及设计器文件

这些文件主要由上游依赖、构建框架或设计器提供。面试讲解可从它们如何支撑项目入手。

- [ProjectController_2/MainForm.Designer.cs](ProjectController_2/MainForm.Designer.cs)
- [ProjectController_2/ProjectEdit.Designer.cs](ProjectController_2/ProjectEdit.Designer.cs)
- [ProjectController_2/ProjectNew.Designer.cs](ProjectController_2/ProjectNew.Designer.cs)
- [Properties/Resources.Designer.cs](Properties/Resources.Designer.cs)
- [Properties/Settings.Designer.cs](Properties/Settings.Designer.cs)

本页列出 24 个可阅读的项目文件，以及 5 个第三方或生成文件。
