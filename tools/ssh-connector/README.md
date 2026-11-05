# SSH Connector 图形化终端

用 Tauri、Rust 和 Vue 管理 SSH 会话与终端。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [src/components/Terminal.vue](src/components/Terminal.vue) | 前端终端 |
| [src/utils/ssh.ts](src/utils/ssh.ts) | 前端调用封装 |
| [src-tauri/src/main.rs](src-tauri/src/main.rs) | Tauri 命令入口 |
| [src-tauri/src/ssh_manager.rs](src-tauri/src/ssh_manager.rs) | SSH 连接和会话 |
| [src-tauri/src/safe_storage.rs](src-tauri/src/safe_storage.rs) | 凭据存储 |
| [src-tauri/src/ai_service.rs](src-tauri/src/ai_service.rs) | AI 预留接口 |

## 一条业务链路

Vue 接收输入并经 Tauri 调用 Rust 会话管理，再把远端输出呈现在终端中。存储与 SSH I/O 分开阅读。

## 运行与验证

准备 Node、Rust 和 Tauri 工具链，按 package.json 安装并执行开发脚本。使用自有测试主机验证。

## 面试可能会问

**为何通过 Rust 处理 SSH？**

本地进程可管理长连接、终端流和凭据，前端只处理终端交互和展示。

**如何确认连接的服务器可信？**

说明主机密钥校验的重要性，再按代码核实现有机制。展示时用已知指纹的测试主机。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
