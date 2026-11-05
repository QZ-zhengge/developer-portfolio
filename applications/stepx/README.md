# StepX 微信云开发小程序

组织步行活动、步数榜单和地图打卡，后端以微信云函数实现。

## 代码从哪里读

| 入口 | 负责什么 |
| --- | --- |
| [app.js](app.js) | 小程序入口与同步流程 |
| [pages/leaderboard](pages/leaderboard) | 榜单页面 |
| [pages/map](pages/map) | 地图打卡 |
| [cloudfunctions/syncSteps](cloudfunctions/syncSteps) | 步数同步 |
| [cloudfunctions/checkin](cloudfunctions/checkin) | 打卡处理 |
| [ARTIFACT-2026-04-22-bugfix.md](ARTIFACT-2026-04-22-bugfix.md) | 真机问题记录 |

## 一条业务链路

页面经云函数查询活动、提交报名或同步步数。地图打卡适合跟踪 marker id、事件与云函数入参的对应关系。

## 运行与验证

用微信开发者工具导入，准备自己的云环境和小程序配置，部署需要的云函数。用测试活动验证登录、榜单和地图。

## 面试可能会问

**如何定位点击地图无响应？**

对照事件类型、marker id 与列表索引，检查数字和字符串比较，再在真机上覆盖地图点与列表两种入口。

**微信步数拿不到时如何处理？**

区分未授权、云函数失败和数据未同步，给出对应提示并避免展示虚假数据。

## 继续阅读

- [逐文件代码索引](CODE_INDEX.md)
- [作品集展示与面试指南](../../docs/INTERVIEW.md)
- [原项目说明与操作细节](README-REFERENCE.md)
