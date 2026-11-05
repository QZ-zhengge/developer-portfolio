# Project Controller

本地多项目编排 + 嵌入式 PowerShell 终端 + 远程状态面板。

## 架构

```
┌──────────────────────────── MainForm (WinForms) ────────────────────────────┐
│  [文件] [运行] [命令] [帮助]                                                  │
│  ┌──────────────── TabControl ────────────────┐                            │
│  │  ● Project A  ● Project B  ● Project C    │  每个项目独立 PowerShell    │
│  │  ┌─ TopBar: ● 运行中 PID 1234 ─[启动][停止][清屏]                       │
│  │  ┌─SplitContainer────────────────────────────────────────────────────┐  │
│  │  │ [预设命令 ListBox]  │  [终端输出 RichTextBox（彩色）]              │  │
│  │  │  ★ 启动后端        │  > npm run dev                                │  │
│  │  │    启动前端        │  > Listening on port 3000                     │  │
│  │  └────────────────────┴───────────────────────────────────────────────┘  │
│  │  [自定义命令输入框]                                          [发送]     │
│  └──────────────────────────────────────────────────────────────────────────┘
│  状态栏：已加载 N 个项目                          Web: http://localhost:9000/│
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ ProjectManager 事件 ─→ 状态变更广播
                                    ▼
┌────────────── WebServer (HttpListener, 同进程, 端口 9000) ──────────────────┐
│  GET /              → web/index.html                                          │
│  GET /style.css     → web/style.css                                           │
│  GET /app.js        → web/app.js                                              │
│  GET /api/status    → JSON 状态快照（每 3 秒被前端轮询）                     │
│  GET /api/health    → 健康检查                                                │
└──────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌───────────────── Web UI (http://localhost:9000) ─────────────────────────────┐
│  浅色极简风 · 3s 自动刷新 · 项目卡片显示：状态 / PID / 启动时间 / 最近输出     │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 技术栈

| 模块 | 选型 | 理由 |
|---|---|---|
| 框架 | .NET Framework 4.7.2 WinForms | 与既有项目一致，零升级成本 |
| JSON | `System.Web.Extensions.JavaScriptSerializer` | .NET Framework 内置，无需 NuGet |
| HTTP | `System.Net.HttpListener` | 内置，单文件 ~150 行，无 ASP.NET 依赖 |
| 终端 | `Process.Start powershell.exe` + stdin/stdout 重定向 | 与真实终端体验一致，支持任意命令 |
| 数据 | `%APPDATA%/ProjectController/projects.json` | 标准应用数据位置 |
| 前端 | 原生 HTML/CSS/JS（零框架） | 极简、零依赖、文件可独立打开 |

## 目录结构

```
Z:\personal_tools\Project_Controller\
├── App.config
├── Program.cs                    # 入口；初始化服务 → MainForm
├── Project_Controller.csproj
├── Project_Controller.slnx
├── Properties\                   # 标准 WinForms 元数据
├── Models\
│   ├── Project.cs                # 项目数据
│   ├── CommandEntry.cs           # 预设命令
│   └── ProjectStatus.cs          # 状态快照
├── Services\
│   ├── CommandStore.cs           # JSON 持久化（原子写）
│   ├── PowerShellRunner.cs       # 单项目 PowerShell 会话
│   ├── ProjectManager.cs         # 项目状态中心管理
│   └── WebServer.cs              # HttpListener @ 9000
├── Forms\
│   ├── MainForm.cs               # 主窗体 + TabControl
│   ├── ProjectTab.cs             # 单项目标签页 UserControl
│   ├── ProjectEditDialog.cs      # 新建/编辑项目
│   └── CommandEditDialog.cs      # 新建/编辑命令
└── web\
    ├── index.html                # 状态页
    ├── style.css                 # 极简浅色主题
    └── app.js                    # 3 秒轮询
```

## 编译与运行

在 Visual Studio 中打开 `Project_Controller.slnx`，F5 即可。

无任何 NuGet 依赖，引用均为 .NET Framework 内置：
- `System.Web.Extensions`（JavaScriptSerializer）
- `System.Net.Http`（HttpListener 在 System.dll，但需要该引用以解析部分类型）

## 使用流程

1. **新建项目**：菜单 文件 → 新建项目。填写名称、工作目录（点击 "…" 浏览）、标签颜色。
2. **新增命令**：切到对应标签页 → 菜单 命令 → 新增命令。填写显示名、PowerShell 命令、勾选"一键启动时自动执行"。
3. **启动单个会话**：在标签页顶部点击 "启动会话"，下方终端即可使用：
   - 双击/回车左侧预设命令 → 发送
   - 在底部输入框输入任意命令 → 回车 → 发送
4. **一键启动**：菜单 运行 → 一键启动全部 RunOnStartup。遍历所有项目，对每个有自启命令的项目：启动会话，然后顺序发送所有 RunOnStartup 命令。
5. **查看远程状态**：浏览器打开 `http://localhost:9000/`，每 3 秒自动刷新。

## 关于 HttpListener 端口 9000

- 监听前缀：`http://localhost:9000/` 与 `http://127.0.0.1:9000/`（不需要 netsh URL ACL）
- 如端口被占用，程序会弹窗提示，主窗口仍可正常使用（仅 Web 不可用）
- 防火墙首次会询问是否允许，请选 "允许"

## 数据文件位置

`%APPDATA%\ProjectController\projects.json`

示例：

```json
[
  {
    "Id": "a1b2c3...",
    "Name": "情绪帮手",
    "WorkingDirectory": "Z:\\projects\\qingxu",
    "Color": "#0078D4",
    "Commands": [
      {
        "Id": "d4e5f6...",
        "Name": "启动后端",
        "Command": "uvicorn main:app --reload --port 8000",
        "Group": "dev",
        "RunOnStartup": true
      }
    ]
  }
]
```

## 安全提示

- 预设命令等于直接执行 PowerShell，请只保存你信任的来源
- Web 服务仅监听 `localhost`，无鉴权；不要在不可信网络下暴露本机
- 命令编辑对话框未做 shell 转义，直接信任用户输入（这是工具的核心定位）
