# WebFiles 私有文件服务

在浏览器查看、上传和下载服务器指定目录中的文件。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [main.py](main.py) | FastAPI 与页面入口 |
| [routers/files.py](routers/files.py) | 文件接口 |
| [routers/auth.py](routers/auth.py) | 认证 |
| [services/file_service.py](services/file_service.py) | 路径与文件操作 |
| [database.py](database.py) | 数据库接入 |
| [SPEC.md](SPEC.md) | 设计说明 |

## 一条业务链路

浏览器经认证后发出文件请求，路由调用文件服务解析目标路径，随后执行读写。重点阅读 validate_path 和下载、上传路径。

## 运行与验证

安装 requirements.txt，配置独立 MySQL 和临时文件根目录后启动。演示用生成的测试文件。

## 面试可能会问

**怎么防目录穿越？**

规范化目标路径并核验其仍在根目录内，同时测试符号链接、绝对路径和边界相似目录。按当前实现和待加固项分别说明。

**数据库和文件系统如何保持一致？**

讨论写文件和写记录之间的失败窗口，考虑临时文件、补偿清理与重试幂等。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
