# 动融配对平台 Python 主版

FastAPI 业务服务，覆盖用户、管理、订单和静态页面。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [main.py](main.py) | 服务组装入口 |
| [apps/user_app](apps/user_app) | 用户路由与业务 |
| [apps/admin_app](apps/admin_app) | 管理路由与业务 |
| [core/database.py](core/database.py) | 数据库连接 |
| [schema.sql](schema.sql) | 表结构 |
| [REFACTORING_PLAN.md](REFACTORING_PLAN.md) | 重构上下文 |

## 一条业务链路

入口组装页面与接口。用户或管理员请求由路由分发给对应服务，核心层负责数据库、鉴权或短信。可以跟一条订单或登录流程。

## 运行与验证

安装 requirements.txt，准备独立 MySQL 并按 schema.sql 建表，检查配置后以 main:app 或 run.py 启动。示例数据由演示者自建。

## 面试可能会问

**为什么拆 router 和 service？**

路由负责 HTTP 边界，业务判断与数据访问留在服务层，便于独立验证和替换入口。

**短信重复请求如何处理？**

说明当前调用边界，再讨论频率限制、验证码过期和重试去重如何验证。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../../docs/INTERVIEW.md)
