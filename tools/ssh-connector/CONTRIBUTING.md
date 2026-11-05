# 贡献指南

感谢你愿意为 SSH Connector 做出贡献！🎉

## 🛠 开发环境搭建

```bash
# 1. 克隆
git clone https://github.com/<your-username>/ssh-connector.git
cd ssh-connector

# 2. 安装前端依赖
npm install

# 3. 启动开发模式
npm run tauri dev
```

> 第一次运行会下载和编译 Rust 依赖，需要 3~8 分钟，请耐心等待。

## 📋 提 PR / Issue 流程

1. **先开 Issue 讨论**——重大改动（架构、新功能、breaking change）请先开 Issue 描述方案，避免做无用功
2. **Fork 仓库**——在自己的分支开发
3. **遵循代码风格**——前端用 Vue 3 `<script setup>` + TS；Rust 用标准 `cargo fmt` / `cargo clippy`
4. **本地验证**——提 PR 前确保 `npm run build` 和 `cargo check` 都通过
5. **写测试**——逻辑改动请附带单元测试或手动验证步骤
6. **Commit 信息清晰**——参考 [Conventional Commits](https://www.conventionalcommits.org/)
   ```
   feat(server): add password auth fallback
   fix(terminal): fix xterm layout overflow
   docs: update README with build steps
   ```

## 🎨 代码风格

### 前端 (Vue + TS)
- Vue 3 `<script setup lang="ts">` 单文件组件
- TypeScript 严格模式（`vue-tsc` 必须通过）
- TailwindCSS 工具类，**不要**新建 scss / 单独的 .css 文件
- 组件拆分粒度：一个文件 ≤ 250 行

### 后端 (Rust)
- 标准 `cargo fmt` 格式
- `cargo clippy` 必须无 warning
- 错误处理用 `Result<T, String>`，不要 `unwrap()`
- Tauri command 用 `async fn`
- 调试日志走 `debug_log` 辅助函数（[ssh_manager.rs](src-tauri/src/ssh_manager.rs)），**不要**直接 `println!`

## 🧪 本地测试

```bash
# 前端类型检查 + 构建
npm run build

# Rust 检查
cd src-tauri && cargo check

# Rust clippy
cd src-tauri && cargo clippy --all-targets

# 全量 build（生成安装包）
npm run tauri build
```

## 🐛 报告 Bug

用 [Bug Report 模板](.github/ISSUE_TEMPLATE/bug_report.yml)，**必须包含**：

- 操作系统版本（Win10 还是 Win11）
- WebView2 Runtime 版本
- 复现步骤（最好附截图 / 录屏）
- 期望 vs 实际行为
- 控制台日志（F12 → Console）

## 💡 提建议

用 [Feature Request 模板](.github/ISSUE_TEMPLATE/feature_request.yml)。

## 📜 行为准则

请阅读 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## ⚖️ License

提交 PR 即表示你同意以 [MIT License](LICENSE) 授权你的贡献。