# SSH Connector

> 一款面向运维 / 开发者 的图形化 SSH 远程服务器管理工具，基于 Tauri + Vue 3 构建。
> 支持服务器连接记忆、一键连接、终端复制粘贴执行，并预留了 AI 接入接口。

![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078d4?logo=windows)
![Tauri](https://img.shields.io/badge/Tauri-1.5-FFC131?logo=tauri)
![Vue](https://img.shields.io/badge/Vue-3.4-42B883?logo=vue.js)
![Rust](https://img.shields.io/badge/Rust-stable-DEA584?logo=rust)
![License](https://img.shields.io/badge/license-MIT-green)

## ✨ 项目简介

SSH Connector 是一个**非安装依赖极简**的桌面应用，主打三大功能：

| 功能 | 说明 |
| ---- | ---- |
| 🖥 **图形化 SSH 管理** | 左侧服务器列表可视化，告别 `ssh user@host` 反复输入 |
| ⚡ **一键连接 + 密码记忆** | 凭据使用系统密钥链 (Windows Credential Manager) 加密保存，点一下就连 |
| 📋 **复制指令执行** | 顶部 "粘贴并执行" 按钮，剪贴板内容一键发送到终端 |
| 🤖 **AI 预留接口** | `ai_service.rs` 已搭好骨架，等你接 OpenAI / 通义千问 / DeepSeek |

技术栈：

- **后端**：Rust + Tauri 1.5 + ssh2 0.9 + tokio + keyring
- **前端**：Vue 3 + TypeScript + TailwindCSS + Pinia + xterm.js

## 📦 已编译好的版本

本仓库根目录的 `src-tauri/target/release/bundle/nsis/` 下已经包含了可以直接发布的安装包：

```
src-tauri/target/release/bundle/nsis/SSH Connector_1.0.0_x64-setup.exe
```

把这个 `.exe` 发给任何 Windows 10/11 用户，**双击安装即可使用**，无需 Node.js / Rust 环境。

> 安装包是**完全干净**的，安装后应用内没有任何服务器配置 / 密码数据，是真正的"零数据全新版本"。

如果你想直接运行绿色版（不安装），可以拷贝这个文件：

```
src-tauri/target/release/SSH Connector.exe
```

> ⚠️ 绿色版首次运行会要求安装 WebView2 Runtime（Win10 老版本需要，Win11 自带）。安装包会自动引导安装。

## 🚀 运行方式（开发模式）

### 前置环境

| 工具 | 版本 | 说明 |
| ---- | ---- | ---- |
| **Node.js** | ≥ 18 | [下载](https://nodejs.org/) |
| **Rust** | stable | [rustup](https://rustup.rs/) |
| **Microsoft C++ Build Tools** | 最新版 | [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)，安装时勾选 "C++ 桌面开发" |
| **WebView2 Runtime** | 已安装 | Win11 自带，Win10 老版本需[手动安装](https://developer.microsoft.com/microsoft-edge/webview2/) |

### 启动开发模式

```bash
# 1. 克隆仓库
git clone https://github.com/<你的用户名>/ssh-connector.git
cd ssh-connector

# 2. 安装前端依赖
npm install

# 3. 启动 Tauri 开发模式（自动跑 Vite + 编译 Rust + 弹出窗口）
npm run tauri dev
```

首次编译 Rust 依赖需要 3~8 分钟，请耐心等待。之后修改代码会增量编译、热重载。

### 编译生产版本

```bash
# 完整打包（生成 NSIS 安装包）
npm run tauri build

# 仅构建前端（用于调试 UI）
npm run build
```

产物位置：

```
src-tauri/target/release/bundle/nsis/SSH Connector_1.0.0_x64-setup.exe   ← 安装包
src-tauri/target/release/SSH Connector.exe                              ← 绿色版
```

### 自定义编译目标

修改 `src-tauri/tauri.conf.json` 中的 `bundle.targets`：

```jsonc
"targets": ["nsis"]        // 仅 NSIS（默认，无需额外依赖）
"targets": ["msi"]         // 仅 MSI，需要先安装 WiX Toolset 3.x
"targets": ["nsis", "msi"] // 两种都生成
```

### 调试日志

```bash
# Windows PowerShell
$env:SSH_CONNECTOR_DEBUG = "1"
npm run tauri dev
```

开启后，Rust 端所有 `[DEBUG]` 调试信息会输出到启动 `tauri dev` 的那个终端窗口，便于排错。

## 🗂 项目结构

```
ssh-connector/
├── src/                          # Vue 前端
│   ├── components/
│   │   ├── AiButton.vue         # AI 助手按钮（左上角）
│   │   ├── ConnectModal.vue      # 添加 / 编辑服务器弹窗
│   │   ├── ContextMenu.vue       # 自定义右键菜单
│   │   ├── ServerCard.vue        # 服务器卡片
│   │   └── Terminal.vue          # xterm.js 终端组件
│   ├── stores/
│   │   └── server.ts             # Pinia 状态管理（服务器列表、连接状态）
│   ├── types/
│   │   └── index.ts              # TypeScript 类型定义
│   ├── utils/
│   │   └── ssh.ts                # SSH 事件监听 + 密码管理
│   ├── App.vue                   # 应用主布局
│   ├── main.ts                   # 入口
│   └── style.css                 # Tailwind + xterm.css
├── src-tauri/                    # Rust 后端
│   ├── icons/                    # 应用图标
│   ├── src/
│   │   ├── main.rs               # Tauri 入口，注册 commands
│   │   ├── ssh_manager.rs        # SSH 连接 / 收发 / PTY / resize
│   │   ├── safe_storage.rs       # 凭据存储（keyring）
│   │   ├── server_store.rs       # 服务器列表持久化（JSON 文件）
│   │   └── ai_service.rs         # AI 接口骨架
│   ├── Cargo.toml
│   ├── build.rs
│   └── tauri.conf.json           # 应用元信息 / 打包配置
├── package.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
└── tsconfig.json
```

## 🔐 数据存储位置

应用运行后，会在以下位置写入数据（**安装包本身不包含这些数据**，全新环境安装是干净的）：

| 数据 | 位置 |
| ---- | ---- |
| 服务器列表 | `%APPDATA%\com.ssh.connector\servers.json` |
| 密码 | Windows Credential Manager（keyring 加密） |

如果想"重置"应用，删除上述两个位置即可，无需重新安装。

## 🤖 接 AI

`src-tauri/src/ai_service.rs` 是 AI 服务的骨架。当前 `handleAiClick()` 默认调用 `ai_analyze` command，可以在这里接入：

- OpenAI / Azure OpenAI
- 通义千问 / DeepSeek / 智谱
- 自建 Ollama 本地模型

前端入口在 `src/components/AiButton.vue`，按钮位置在窗口左上角 SSH Connector 标题右侧。

## 🐛 常见问题

<details>
<summary><b>首次 `npm run tauri dev` 报 "cargo not found"</b></summary>

安装 Rust 后需要重启终端 / VSCode，让 `PATH` 生效。或手动 `set PATH=%USERPROFILE%\.cargo\bin;%PATH%`。
</details>

<details>
<summary><b>编译报 "link.exe not found" / "MSVC link"</b></summary>

需要安装 Visual Studio Build Tools，安装时勾选 "C++ 桌面开发" 工作负载。
</details>

<details>
<summary><b>打包报 "failed to rename ssh-connector.exe to SSH Connector.exe: 拒绝访问"</b></summary>

之前 `tauri dev` 进程没关，残留的 `ssh-connector.exe` 锁住了文件。先杀掉：

```powershell
Get-Process -Name "ssh-connector","SSH Connector" | Stop-Process -Force
Remove-Item "src-tauri\target\release\ssh-connector.exe","src-tauri\target\release\SSH Connector.exe" -Force
```
</details>

<details>
<summary><b>终端显示乱码 / 排版错位</b></summary>

应用的 `[DEBUG]` 日志默认是关闭的（通过环境变量 `SSH_CONNECTOR_DEBUG=1` 开启）。如果你在生产版本里看到了 `[DEBUG]` 残留，说明那是 Rust 端 emit 到 `ssh-output` 的真实数据，可以提 issue。
</details>

<details>
<summary><b>Windows Defender 把 exe 当病毒删了</b></summary>

首次编译产物会被杀软扫描。可以把 `src-tauri/target/` 加入 Defender 排除列表：

```powershell
Add-MpPreference -ExclusionPath "<项目路径>\src-tauri\target"
```
</details>

## 📜 License

[MIT](./LICENSE)

## 🙏 致谢

- [Tauri](https://tauri.app/) - 桌面应用框架
- [xterm.js](https://xtermjs.org/) - 终端模拟器
- [ssh2-rs](https://github.com/alexcrichton/ssh2-rs) - libssh2 的 Rust 绑定
- [keyring](https://github.com/hwchen/keyring-rs) - 系统密钥链封装