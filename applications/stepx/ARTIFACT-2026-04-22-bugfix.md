# Bug修复：三个真机调试问题
**时间：** 2026-04-22 10:08
**文件：** `Z:\.qclaw\StepX\`

---

## 问题 1：排行榜登录按钮点击后无反应

### 根因
`pages/leaderboard/index.js` 的 `checkLoginAndInit()` 只处理了 `code: -2`（超时），但 `code: -1`（其他失败）没有显示任何提示，导致"登录中"浮窗消失后用户不知道发生了什么。

### 修复
- `code: -2` → 弹窗提示云函数部署步骤
- `code: -1` → `wx.showToast('登录失败，请检查网络后重试')`
- `code: 0` → 正常设置 `isLoggedIn: true`
- 同时把 `exportData` 的 `async success` 回调改成 `await wx.showModal()` 链式调用（微信不等待 success 回调里的 async）

---

## 问题 2：地图打卡点击打卡点没有反应

### 根因（三个叠加 bug）
1. **marker `id` 类型不匹配**：`onMarkerTap` 里 `checkpoints` 数组的 `id` 可能是字符串，但 Map marker 的 `id` 是数字，`find` 找不到任何元素
2. **`e.currentTarget.dataset.markerId` 取错了**：这是 ListItem 的 `data-marker-id="{{index}}"`，但 Map `markertap` 事件里 markerId 在 `e.detail.markerId`，不在 dataset 里
3. **marker tap 不触发 `bindtap`**：Map 组件的 `bindtap` 是普通 tap，`bindmarkertap` 才是 marker 专属事件，WXML 里用了 `bindmarkertap="onMarkerTap"`，所以列表项的 `bindtap="onMarkerTap"` 不受影响，但 marker tap 取错了 markerId

### 修复
- `loadData()` 里构建 markers 时直接用 `cp.id`（与 checkpoints 数组一致）
- `onMarkerTap` 优先取 `e.currentTarget.dataset.index`（列表项），找不到再用 `e.detail.markerId`（地图 marker）
- `find` 时两边都转 `String()` 比较（防类型不一致）
- 列表项 WXML：`data-marker-id="{{index}}"` → `data-index="{{index}}"`（更清晰）

---

## 问题 3：授权微信步数后没有同步数据

### 根因
`app.js` 的 `_autoSyncSteps()` 失败时只有 `console.log`，没有 UI 反馈，用户点完授权不知道步数有没有存进去。

### 修复
- `werun.code !== 0` → 打印失败原因（调试用）
- `syncSteps` 返回 `code: -2` → `console.warn('syncSteps 云函数未部署，步数仅本地缓存')`
- 其他失败 → `console.warn('步数同步失败: ' + message)`

---

## 修改的文件
| 文件 | 改动 |
|------|------|
| `pages/leaderboard/index.js` | 登录失败提示 + exportData async 回调修复 |
| `pages/map/index.js` | markerId 类型匹配 + onMarkerTap 逻辑 + 列表项 index |
| `app.js` | _autoSyncSteps 失败提示 |
