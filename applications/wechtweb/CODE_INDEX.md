# 健步行微信小程序 · 代码索引

从 [项目 README](README.md) 了解主流程。下表把当前快照中的源码、页面、脚本与主要配置按目录列出。职责根据代码声明与目录用途概括。

| 文件 | 职责或阅读线索 |
| --- | --- |
| [app.js](app.js) | 小程序初始化 |
| [app.json](app.json) | 应用或子模块入口 |
| [gen_icons.py](gen_icons.py) | 该目录下的业务实现或工具代码。可从 `create_png` 、 `chunk` 、 `make_home_icon` 、 `make_rank_icon` 开始 |
| [gen_markers.py](gen_markers.py) | 该目录下的业务实现或工具代码。可从 `create_png` 、 `chunk` 、 `make_marker` 、 `main` 开始 |
| [generate_icon.js](generate_icon.js) | 该目录下的业务实现或工具代码。可从 `generateIcon` 开始 |
| [package.json](package.json) | 提供工程配置、界面资源或结构化数据 |
| [pages/activity/index.js](pages/activity/index.js) | 应用或子模块入口 |
| [pages/activity/index.json](pages/activity/index.json) | 应用或子模块入口 |
| [pages/activity/index.wxml](pages/activity/index.wxml) | 应用或子模块入口 |
| [pages/activity/index.wxss](pages/activity/index.wxss) | 应用或子模块入口 |
| [pages/create/index.js](pages/create/index.js) | 应用或子模块入口 |
| [pages/create/index.json](pages/create/index.json) | 应用或子模块入口 |
| [pages/create/index.wxml](pages/create/index.wxml) | 应用或子模块入口 |
| [pages/create/index.wxss](pages/create/index.wxss) | 应用或子模块入口 |
| [pages/home/index.js](pages/home/index.js) | 应用或子模块入口 |
| [pages/home/index.json](pages/home/index.json) | 应用或子模块入口 |
| [pages/home/index.wxml](pages/home/index.wxml) | 应用或子模块入口 |
| [pages/home/index.wxss](pages/home/index.wxss) | 应用或子模块入口 |
| [pages/join/index.js](pages/join/index.js) | 应用或子模块入口 |
| [pages/join/index.json](pages/join/index.json) | 应用或子模块入口 |
| [pages/join/index.wxml](pages/join/index.wxml) | 应用或子模块入口 |
| [pages/join/index.wxss](pages/join/index.wxss) | 应用或子模块入口 |
| [pages/leaderboard/index.js](pages/leaderboard/index.js) | 应用或子模块入口 |
| [pages/leaderboard/index.json](pages/leaderboard/index.json) | 应用或子模块入口 |
| [pages/leaderboard/index.wxml](pages/leaderboard/index.wxml) | 应用或子模块入口 |
| [pages/leaderboard/index.wxss](pages/leaderboard/index.wxss) | 应用或子模块入口 |
| [pages/map/index.js](pages/map/index.js) | 应用或子模块入口 |
| [pages/map/index.json](pages/map/index.json) | 应用或子模块入口 |
| [pages/map/index.wxml](pages/map/index.wxml) | 应用或子模块入口 |
| [pages/map/index.wxss](pages/map/index.wxss) | 应用或子模块入口 |
| [pages/my/index.js](pages/my/index.js) | 应用或子模块入口 |
| [pages/my/index.json](pages/my/index.json) | 应用或子模块入口 |
| [pages/my/index.wxml](pages/my/index.wxml) | 应用或子模块入口 |
| [pages/my/index.wxss](pages/my/index.wxss) | 应用或子模块入口 |
| [project.config.json](project.config.json) | 提供工程配置、界面资源或结构化数据 |
| [server/init.sql](server/init.sql) | 数据库结构。可从 `ENUM` 开始 |
| [server/package.json](server/package.json) | 提供工程配置、界面资源或结构化数据 |
| [server/server.js](server/server.js) | Express 路由。可从 `initDatabase` 、 `ENUM` 、 `generateToken` 、 `verifyToken` 开始 |
| [sitemap.json](sitemap.json) | 提供工程配置、界面资源或结构化数据 |
| [test_jimp.js](test_jimp.js) | 验证功能或回归场景 |
| [utils/api.js](utils/api.js) | 请求封装。可从 `getToken` 、 `request` 、 `get` 、 `post` 开始 |

本页列出 41 个可阅读的项目文件，以及 0 个第三方或生成文件。
