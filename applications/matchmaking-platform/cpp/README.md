# 动融配对平台 C++ 重写

在 Crow/CMake 中重建配对平台的服务和页面。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [src/main.cpp](src/main.cpp) | 启动和装配 |
| [src/apps/user_app](src/apps/user_app) | 用户路由与业务 |
| [src/apps/admin_app](src/apps/admin_app) | 后台路由与业务 |
| [src/core/database.cpp](src/core/database.cpp) | 数据库接入 |
| [CMakeLists.txt](CMakeLists.txt) | 构建声明 |
| [frontend](frontend) | 静态页面 |

## 一条业务链路

请求经 Crow 路由进入对应服务，业务层通过数据库、安全与短信模块调用外部资源。对照 Python 版的同一接口最容易看出迁移边界。

## 运行与验证

用 CMake 准备编译器及构建文件声明的库，再配置测试数据库和服务。当前归档未重新编译完整工程。

## 面试可能会问

**重写项目应如何评估收益？**

先保证行为一致，再用同一环境对延迟、吞吐、资源和部署成本做对比。没有基准数据时只讨论架构选择。

**C++ 接口怎么回归？**

复用 Python 版的请求样本，对比状态码、响应字段和数据库副作用。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
