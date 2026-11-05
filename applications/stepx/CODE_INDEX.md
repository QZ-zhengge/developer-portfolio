# StepX 微信云开发小程序 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [app.js](app.js) | 小程序入口与同步流程 |
| [app.json](app.json) | 应用或子模块入口 |
| [app.wxss](app.wxss) | 应用或子模块入口 |
| [cloudfunctions/checkin/index.js](cloudfunctions/checkin/index.js) | 应用或子模块入口 |
| [cloudfunctions/checkin/package.json](cloudfunctions/checkin/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/createActivity/index.js](cloudfunctions/createActivity/index.js) | 应用或子模块入口 |
| [cloudfunctions/createActivity/package.json](cloudfunctions/createActivity/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/deleteActivity/index.js](cloudfunctions/deleteActivity/index.js) | 应用或子模块入口 |
| [cloudfunctions/deleteActivity/package.json](cloudfunctions/deleteActivity/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/getActivities/index.js](cloudfunctions/getActivities/index.js) | 应用或子模块入口。可从 `getActivityStatus` 开始 |
| [cloudfunctions/getActivities/package.json](cloudfunctions/getActivities/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/getActivityDetail/index.js](cloudfunctions/getActivityDetail/index.js) | 应用或子模块入口 |
| [cloudfunctions/getActivityDetail/package.json](cloudfunctions/getActivityDetail/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/getLeaderboard/index.js](cloudfunctions/getLeaderboard/index.js) | 应用或子模块入口。可从 `formatDate` 、 `getGroupRank` 开始 |
| [cloudfunctions/getLeaderboard/package.json](cloudfunctions/getLeaderboard/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/joinActivity/index.js](cloudfunctions/joinActivity/index.js) | 应用或子模块入口 |
| [cloudfunctions/joinActivity/package.json](cloudfunctions/joinActivity/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/login/index.js](cloudfunctions/login/index.js) | 应用或子模块入口 |
| [cloudfunctions/login/package.json](cloudfunctions/login/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/quickstartFunctions/config.json](cloudfunctions/quickstartFunctions/config.json) | 配置构建、应用启动或环境参数 |
| [cloudfunctions/quickstartFunctions/index.js](cloudfunctions/quickstartFunctions/index.js) | 应用或子模块入口 |
| [cloudfunctions/quickstartFunctions/package.json](cloudfunctions/quickstartFunctions/package.json) | 提供工程配置、界面资源或结构化数据 |
| [cloudfunctions/syncSteps/index.js](cloudfunctions/syncSteps/index.js) | 应用或子模块入口 |
| [cloudfunctions/syncSteps/package.json](cloudfunctions/syncSteps/package.json) | 提供工程配置、界面资源或结构化数据 |
| [pages/activity/index.js](pages/activity/index.js) | 应用或子模块入口 |
| [pages/activity/index.wxml](pages/activity/index.wxml) | 应用或子模块入口 |
| [pages/activity/index.wxss](pages/activity/index.wxss) | 应用或子模块入口 |
| [pages/create/index.js](pages/create/index.js) | 应用或子模块入口 |
| [pages/create/index.wxml](pages/create/index.wxml) | 应用或子模块入口 |
| [pages/create/index.wxss](pages/create/index.wxss) | 应用或子模块入口 |
| [pages/home/index.js](pages/home/index.js) | 应用或子模块入口 |
| [pages/home/index.wxml](pages/home/index.wxml) | 应用或子模块入口 |
| [pages/home/index.wxss](pages/home/index.wxss) | 应用或子模块入口 |
| [pages/join/index.js](pages/join/index.js) | 应用或子模块入口 |
| [pages/join/index.wxml](pages/join/index.wxml) | 应用或子模块入口 |
| [pages/join/index.wxss](pages/join/index.wxss) | 应用或子模块入口 |
| [pages/leaderboard/index.js](pages/leaderboard/index.js) | 应用或子模块入口 |
| [pages/leaderboard/index.wxml](pages/leaderboard/index.wxml) | 应用或子模块入口 |
| [pages/leaderboard/index.wxss](pages/leaderboard/index.wxss) | 应用或子模块入口 |
| [pages/map/index.js](pages/map/index.js) | 应用或子模块入口 |
| [pages/map/index.wxml](pages/map/index.wxml) | 应用或子模块入口 |
| [pages/map/index.wxss](pages/map/index.wxss) | 应用或子模块入口 |
| [pages/my/index.js](pages/my/index.js) | 应用或子模块入口 |
| [pages/my/index.wxml](pages/my/index.wxml) | 应用或子模块入口 |
| [pages/my/index.wxss](pages/my/index.wxss) | 应用或子模块入口 |
| [project.config.json](project.config.json) | 提供工程配置、界面资源或结构化数据 |
| [sitemap.json](sitemap.json) | 提供工程配置、界面资源或结构化数据 |
| [uploadCloudFunction.sh](uploadCloudFunction.sh) | 提供运行、构建或部署辅助 |
| [utils/cloud.js](utils/cloud.js) | 该目录下的业务实现或工具代码。可从 `db` 、 `callFunction` 、 `ensureUser` 、 `getUserStats` 开始 |
| [utils/format.wxs](utils/format.wxs) | 该目录下的业务实现或工具代码 |

本页列出 50 个可阅读的项目文件，以及 0 个第三方或生成文件。
