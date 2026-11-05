# Security Policy

## 🔒 安全声明

SSH Connector 是一款**本地工具**，所有 SSH 连接、密码、密钥都直接在你的电脑上处理，**不会上传到任何第三方服务器**。

应用使用的存储方式：

| 数据 | 存储位置 | 加密 |
| ---- | -------- | ---- |
| 服务器列表 | `%APPDATA%\com.ssh.connector\servers.json` | 明文（不含密码） |
| 密码 | Windows Credential Manager | **系统级加密**（DPAPI） |
| 临时密钥 | ssh-agent / 系统 keyring | 系统级 |

> 应用代码本身**不存储、不传输、不分析**任何用户凭据。

## 🐞 报告漏洞

我们非常重视安全问题。如果你发现了**潜在的安全漏洞**，请**不要**通过公开的 GitHub Issue 报告。

**请通过以下方式私下联系我们：**

📧 **\<your-email@example.com\>**

报告邮件请包含：

1. 漏洞的简要描述
2. 复现步骤（PoC 优先）
3. 受影响的版本（commit hash 或 release tag）
4. 潜在影响评估
5. （可选）建议的修复方向

我们承诺：

- ⏱ **48 小时内**首次响应
- 🔍 **7 天内**评估严重程度并出修复计划
- 🛠 **30 天内**（对严重漏洞）发布补丁版本
- 🙏 修复发布后，在 release notes / commit 信息中**致谢**报告者（除非你希望匿名）

## 📊 严重程度分级

| 级别 | 说明 | 响应时限 |
| ---- | ---- | -------- |
| **Critical** | 远程代码执行、凭据明文泄露 | 24 小时 |
| **High** | 本地权限提升、绕过认证 | 7 天 |
| **Medium** | 信息泄露、DoS | 30 天 |
| **Low** | 弱加密、UX 风险 | 下一版本 |

## ✅ 已确认的安全实践

- [x] 密码使用 Windows Credential Manager（系统 DPAPI 加密），不是明文文件
- [x] 前端 CSP 限制 `unsafe-eval` / `unsafe-inline` 来源
- [x] Rust 后端通过 `cargo audit` 检查依赖已知漏洞
- [x] Tauri `allowlist: { all: true }` —— **注意**：发布前会按需收紧权限（当前为开发期简化配置）

## 📦 支持的版本

| 版本 | 支持状态 |
| ---- | -------- |
| 最新 release | ✅ 活跃支持 |
| 上一 release | ⚠️ 仅修复严重漏洞 |
| 更早版本 | ❌ 不再支持，请升级 |

## 🙏 致谢

感谢以下安全研究者和社区成员的负责任披露（按时间排序）：

<!-- 修复发布后补充：- [@researcher](https://github.com/researcher) for CVE-YYYY-NNNN -->

---

> 本项目遵循 [GitHub 推荐的披露流程](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability)。