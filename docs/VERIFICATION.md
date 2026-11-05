# 运行与验证说明

| 项目 | 入口 | 本次验证 |
| --- | --- | --- |
| CueMix | 先安装 Go、Wails 和前端依赖并构建 `frontend/dist`，在工程目录运行 `wails build`。Windows 运行依赖 WebView2 | `internal/ncm` 测试通过。完整构建需外部 Go 模块和前端产物，当前环境未完成验证 |
| Windows 取色器 | 在 Visual Studio 打开 `color_Choose.slnx`，选择所安装的 C++ 工具链 | 已确认原目录有 EXE 与项目文件。整理版未重新编译 |
| NAT Tunnel | 分别运行 `go build ./cmd/server` 和 `go build ./cmd/client`，运行时填入自己的服务地址与认证配置 | `go test ./...` 通过编译及 vet，工程当前无测试用例；未进行实际隧道连通性测试 |
| 饥荒服务端工具 | 阅读项目内监控说明，按本地 DST 实例配置 Python 监控和 Lua Mod | 保留通用监控与 Mod，现场登录和部署脚本省略。未访问游戏服务器 |
| ColorMate | 按训练手册准备数据与 CLIP 基础权重，再运行 `scripts/train_lora.py` | 已确认原目录存在训练输出。数据、权重和虚拟环境另行提供，未重跑训练 |

NAT Tunnel 的整理副本将客户端源码转为 UTF-8，调整服务端帮助输出以通过 vet，并把缺少嵌入资源的旧 GUI 试验移到 [参考源码](../featured/nat-tunnel/docs/legacy-gui.go.txt)。实际客户端的内嵌 Web 界面仍位于客户端入口。

Android 工程需要 Android SDK、Gradle 和自己的本地配置。归档时排除了 Gradle Wrapper 二进制，可用本地 Gradle 或 IDE 重新生成。部分历史 C++ 工程需补齐其构建文件声明的依赖。涉及数据库的服务需要按 schema 建库并添加自己的演示数据。配置模板和源码中的示例值已处理，实际第三方服务连通性需在对应的测试环境验证。
