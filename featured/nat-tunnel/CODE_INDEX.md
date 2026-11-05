# NAT Tunnel 内网穿透工具 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [build_client.bat](build_client.bat) | 提供运行、构建或部署辅助 |
| [build_server.bat](build_server.bat) | 提供运行、构建或部署辅助 |
| [build_server.sh](build_server.sh) | 提供运行、构建或部署辅助 |
| [cmd/client/main.go](cmd/client/main.go) | 客户端与内嵌管理界面。可从 `TunnelInfo` 、 `TunnelConfig` 、 `Config` 、 `App` 开始 |
| [cmd/server/main.go](cmd/server/main.go) | 服务端启动和选项。可从 `main` 开始 |
| [internal/client/client.go](internal/client/client.go) | 该目录下的业务实现或工具代码。可从 `TunnelConfig` 、 `ClientConfig` 、 `Client` 、 `Tunnel` 开始 |
| [internal/common/protocol.go](internal/common/protocol.go) | 消息序列化与读写。可从 `Message` 、 `NewMessage` 、 `Serialize` 、 `ParseMessage` 开始 |
| [internal/server/proxy.go](internal/server/proxy.go) | 转发逻辑。可从 `ProxyManager` 、 `Tunnel` 、 `ClientConn` 、 `NewProxyManager` 开始 |
| [internal/server/server.go](internal/server/server.go) | 连接、隧道和心跳。可从 `ServerConfig` 、 `Server` 、 `NewServer` 、 `Start` 开始 |
| [main.go](main.go) | 应用或子模块入口。可从 `main` 、 `add` 开始 |

本页列出 10 个可阅读的项目文件，以及 0 个第三方或生成文件。
