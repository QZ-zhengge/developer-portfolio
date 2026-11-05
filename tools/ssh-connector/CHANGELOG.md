# 更新日志

所有重要变更都会记录在此文件。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 计划中
- AI 接入：OpenAI / 通义千问 / DeepSeek / Ollama
- 服务器分组 + 标签
- SFTP 文件管理面板
- 多标签终端（同时开多个连接）
- 主题切换（亮色 / 暗色 / 跟随系统）

## [1.0.0] - 2026-07-24

### ✨ 新增
- 图形化 SSH 服务器管理界面
- 一键连接 + 凭据记忆（Windows Credential Manager）
- 自定义右键菜单（完全拦截浏览器默认菜单）
- "粘贴并执行" 按钮（剪贴板内容一键发送）
- AI 助手按钮（左上角标题栏右侧，接口已预留）
- PTY 分配 + 终端尺寸同步（`window_change`）
- xterm.js 终端渲染，含输出缓冲区
- NSIS 安装包自动打包

### 🐛 修复
- 修复 `tauri dev` 点击卡片无反应、无法断开问题
- 修复终端不显示命令行界面问题
- 修复 `[DEBUG]` 中文混入终端导致排版错乱
- 修复死锁：read/write 改为非阻塞 + 超时重试
- 修复 `ssh2 = "0.10"` 编译错误，降级为 `0.9`
- 修复左侧面板布局冲突（断开按钮绝对定位）

### 📦 构建
- Tauri 1.5 bundle active
- 启用 NSIS 打包目标
- 加入 Windows Defender 排除路径建议
- 完整 `.gitignore` / `.gitattributes` 配置

### 📜 文档
- 完善 README：项目简介 / 运行方式 / 编译产物位置 / 排错指南
- CONTRIBUTING.md 贡献指南
- CODE_OF_CONDUCT.md 行为准则
- SECURITY.md 漏洞披露流程

[Unreleased]: https://github.com/<your-username>/ssh-connector/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/<your-username>/ssh-connector/releases/tag/v1.0.0