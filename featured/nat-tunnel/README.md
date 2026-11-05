# NAT Tunnel 内网穿透工具

将本地 TCP 服务经服务端中转暴露给指定客户端，提供连接、转发和管理流程。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [cmd/client/main.go](cmd/client/main.go) | 客户端与内嵌管理界面 |
| [cmd/server/main.go](cmd/server/main.go) | 服务端启动和选项 |
| [internal/common/protocol.go](internal/common/protocol.go) | 消息序列化与读写 |
| [internal/server/server.go](internal/server/server.go) | 连接、隧道和心跳 |
| [internal/server/proxy.go](internal/server/proxy.go) | 转发逻辑 |

## 一条业务链路

客户端先建立连接并请求创建隧道，服务端监听转发端口。阅读消息帧、建隧道、转发和关闭路径，再检查超时或断线如何释放连接。

## 运行与验证

在工程目录执行 go test ./... 和 go build ./cmd/server、go build ./cmd/client。配置自己的地址与认证参数。已通过 Go 编译和 vet，连通性需用自有测试服务验证。

## 面试可能会问

**TCP 有粘包时怎么办？**

TCP 提供字节流，协议要自己定义边界。这个项目按帧头及长度读满消息，再解析类型和载荷。

**断网和重连时最值得验证什么？**

验证心跳超时、连接回收、原端口释放以及重连后隧道恢复，确认不会同时留下两份活动状态。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
