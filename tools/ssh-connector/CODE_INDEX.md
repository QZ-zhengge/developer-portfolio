# SSH Connector 图形化终端 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [create_icon.cjs](create_icon.cjs) | 该目录下的业务实现或工具代码 |
| [create_icon.js](create_icon.js) | 该目录下的业务实现或工具代码 |
| [create_icon.mjs](create_icon.mjs) | 该目录下的业务实现或工具代码。可从 `crc32` 、 `createChunk` 开始 |
| [download_icon.cjs](download_icon.cjs) | 该目录下的业务实现或工具代码 |
| [index.html](index.html) | 应用或子模块入口 |
| [package.json](package.json) | 提供工程配置、界面资源或结构化数据 |
| [postcss.config.js](postcss.config.js) | 该目录下的业务实现或工具代码 |
| [src-tauri/build.rs](src-tauri/build.rs) | 配置构建、应用启动或环境参数。可从 `main` 开始 |
| [src-tauri/src/ai_service.rs](src-tauri/src/ai_service.rs) | AI 预留接口。可从 `AiService` 、 `new` 、 `analyze` 、 `suggest_command` 开始 |
| [src-tauri/src/main.rs](src-tauri/src/main.rs) | Tauri 命令入口。可从 `main` 、 `get_servers` 、 `save_server` 、 `delete_server` 开始 |
| [src-tauri/src/safe_storage.rs](src-tauri/src/safe_storage.rs) | 凭据存储。可从 `SafeStorage` 、 `new` 、 `get_password` 、 `save_password` 开始 |
| [src-tauri/src/server_store.rs](src-tauri/src/server_store.rs) | 管理本地状态、偏好或持久化。可从 `ServerStore` 、 `new` 、 `get_servers` 、 `save_server` 开始 |
| [src-tauri/src/ssh_manager.rs](src-tauri/src/ssh_manager.rs) | SSH 连接和会话。可从 `init_debug_mode` 、 `is_debug` 、 `debug_log` 、 `ConnectionState` 开始 |
| [src-tauri/tauri.conf.json](src-tauri/tauri.conf.json) | 提供工程配置、界面资源或结构化数据 |
| [src/App.vue](src/App.vue) | 应用或子模块入口。可从 `handleAddServer` 、 `handleEditServer` 、 `handleSaveServer` 、 `handleDeleteServer` 开始 |
| [src/components/AiButton.vue](src/components/AiButton.vue) | 实现页面、组件或用户交互。可从 `handleAiClick` 开始 |
| [src/components/ConnectModal.vue](src/components/ConnectModal.vue) | 实现页面、组件或用户交互。可从 `handleSubmit` 、 `handleClose` 开始 |
| [src/components/ContextMenu.vue](src/components/ContextMenu.vue) | 实现页面、组件或用户交互。可从 `MenuItem` 、 `handleClick` 、 `handleOutsideClick` 开始 |
| [src/components/ServerCard.vue](src/components/ServerCard.vue) | 实现页面、组件或用户交互。可从 `handleRightClick` 、 `handleMenuSelect` 、 `closeMenu` 开始 |
| [src/components/Terminal.vue](src/components/Terminal.vue) | 前端终端。可从 `initTerminal` 、 `flushBuffer` 、 `destroyTerminal` 、 `handleResize` 开始 |
| [src/main.ts](src/main.ts) | 应用或子模块入口 |
| [src/stores/server.ts](src/stores/server.ts) | 管理本地状态、偏好或持久化。可从 `useServerStore` 、 `loadServers` 、 `saveServer` 、 `deleteServer` 开始 |
| [src/style.css](src/style.css) | 定义界面样式与布局 |
| [src/types/index.ts](src/types/index.ts) | 应用或子模块入口。可从 `ServerConfig` 、 `ConnectionStatus` 、 `TerminalData` 开始 |
| [src/utils/ssh.ts](src/utils/ssh.ts) | 前端调用封装。可从 `stripDebugLines` 、 `setupSshEventListeners` 、 `getPassword` 、 `savePassword` 开始 |
| [tailwind.config.js](tailwind.config.js) | 该目录下的业务实现或工具代码 |
| [tsconfig.json](tsconfig.json) | 提供工程配置、界面资源或结构化数据 |
| [tsconfig.node.json](tsconfig.node.json) | 提供工程配置、界面资源或结构化数据 |
| [vite.config.ts](vite.config.ts) | 配置构建、应用启动或环境参数 |

本页列出 29 个可阅读的项目文件，以及 0 个第三方或生成文件。
