# Windows HTTP 文件分发工具

选择本地文件并启动 HTTP 下载，适合在测试局域网展示端到端流程。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [Form1.cs](Form1.cs) | 操作界面 |
| [HttpFileServer.cs](HttpFileServer.cs) | 监听、文件映射和下载响应 |
| [PublicIPHelper.cs](PublicIPHelper.cs) | 地址辅助 |
| [FileInfoItem.cs](FileInfoItem.cs) | 文件信息模型 |
| [Download.slnx](Download.slnx) | 解决方案 |

## 一条业务链路

窗体把用户选择的文件注册到文件名映射，HTTP 服务处理列表与文件响应，通过事件把请求或下载状态回传窗体。

## 运行与验证

使用 Visual Studio 打开 Download.slnx 并构建。用测试文件、回环地址或受控网络验证监听和下载。

## 面试可能会问

**怎样避免任意文件被下载？**

解释当前服务通过已注册文件名到路径的映射提供文件，并验证未知文件名、编码和目录穿越请求。

**大文件怎样避免内存占用？**

从 ServeFile 检查响应写入方式，再用大文件和并发请求观察内存与限流。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
