# 动融用户与管理门户历史版

保存用户端和后台分别运行时的原始拆分形态。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [user_portal/main.py](user_portal/main.py) | 用户服务 |
| [admin_portal/main.py](admin_portal/main.py) | 管理服务 |
| [user_portal/auth.py](user_portal/auth.py) | 用户认证 |
| [user_portal/db.py](user_portal/db.py) | 数据库访问 |
| [static](static) | 公共静态资源 |

## 一条业务链路

两个入口分别处理面向用户和管理人员的业务，可由各入口追到页面、认证与存储。

## 运行与验证

按 user_portal 中的依赖说明配置环境，为两个应用分别准备测试配置。历史快照未重新部署。

## 面试可能会问

**为何先拆成两个门户？**

便于分别迭代使用场景和权限。统一服务后依然需要保留业务边界。

**如何发现两端重复实现？**

对照配置、认证、错误处理和数据库访问，在确认行为一致后才抽公共逻辑。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../../../docs/INTERVIEW.md)
