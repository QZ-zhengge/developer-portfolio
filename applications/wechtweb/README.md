# 健步行微信小程序

提供步数、活动、排行和地图打卡，配套 Express/MySQL 服务。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [app.js](app.js) | 小程序初始化 |
| [utils/api.js](utils/api.js) | 请求封装 |
| [pages](pages) | 活动、榜单和打卡界面 |
| [server/server.js](server/server.js) | Express 路由 |
| [server/init.sql](server/init.sql) | 数据库结构 |

## 一条业务链路

小程序把活动和用户请求发送给服务端，服务根据路由查询或更新 MySQL，再把结果返回页面。可用测试活动演示创建到排行。

## 运行与验证

在微信开发者工具导入前端，在 server 按依赖清单配置 Node 与 MySQL，初始化测试库并设置小程序域名和测试凭据。

## 面试可能会问

**和 StepX 有什么架构差异？**

两者业务相似。这里自己维护 Express API 和 MySQL，StepX 通过云函数和云数据库托管后端。

**打卡如何避免重复记录？**

从接口的活动和用户标识讲起，再讨论服务端唯一约束、幂等和并发请求测试。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
