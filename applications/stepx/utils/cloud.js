/**
 * StepX - 微信云开发数据操作层
 * 所有数据读写通过微信云数据库 + 云函数完成
 */

// 懒加载：wx.cloud.init() 在 app.js onLaunch 时才执行，
// cloud.js 被 require 时 init 尚未调用，所以这里不能直接访问 wx.cloud
let _db = null
function db() {
  if (!_db) {
    _db = wx.cloud.database()
  }
  return _db
}

// ============ 云函数调用封装 ============
function callFunction(name, data = {}, timeoutMs = 20000) {
  return new Promise((resolve) => {
    let settled = false
    const done = (val) => { if (!settled) { settled = true; resolve(val) } }

    const timer = setTimeout(() => {
      console.error(`云函数[${name}]调用超时 (${timeoutMs}ms)`)
      done({ code: -2, message: `调用超时，请检查「${name}」云函数是否已上传`, name })
    }, timeoutMs)

    wx.cloud.callFunction({
      name,
      data,
      timeout: timeoutMs,
      success: (res) => {
        clearTimeout(timer)
        done(res.result || {})
      },
      fail: (err) => {
        clearTimeout(timer)
        console.error(`云函数[${name}]调用失败:`, err)
        done({ code: -1, message: err.errMsg || '云函数调用失败' })
      }
    })
  })
}

// ============ 用户相关 ============

// 获取或创建用户
function ensureUser() {
  return callFunction('login', {})
}

// 获取用户统计
function getUserStats() {
  return callFunction('getUserStats', {})
}

// ============ 活动相关 ============

// 创建活动
function createActivity(data) {
  return callFunction('createActivity', data)
}

// 获取活动列表
function getActivities(type) {
  return callFunction('getActivities', { type })
}

// 获取活动详情
function getActivityDetail(activityId) {
  return callFunction('getActivityDetail', { activityId })
}

// 删除活动
function deleteActivity(activityId) {
  return callFunction('deleteActivity', { activityId })
}

// 加入活动
function joinActivity(data) {
  return callFunction('joinActivity', data)
}

// ============ 排行榜 ============

function getLeaderboard(params) {
  return callFunction('getLeaderboard', params)
}

// ============ 步数 ============

function syncSteps(steps) {
  return callFunction('syncSteps', { steps })
}

// ============ 打卡 ============

function doCheckin(data) {
  return callFunction('checkin', data)
}

function getCheckins(activityId) {
  return callFunction('getActivityDetail', { activityId, includeCheckins: true })
}

// ============ 工具函数 ============

function stepToKm(steps) {
  return ((steps * 0.7) / 1000).toFixed(2)
}

function formatDate(date) {
  const d = date instanceof Date ? date : new Date(date)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

function formatDateTime(date) {
  const d = date instanceof Date ? date : new Date(date)
  return `${formatDate(d)} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function formatStep(step) {
  if (step >= 10000) return (step / 10000).toFixed(1) + '万'
  return step.toLocaleString()
}

// 导出CSV（本地写入）
function exportCSV(content, filename) {
  return new Promise((resolve, reject) => {
    const filePath = `${wx.env.USER_DATA_PATH}/${filename}_${Date.now()}.csv`
    const fs = wx.getFileSystemManager()
    fs.writeFile({
      filePath,
      data: '\ufeff' + content,
      encoding: 'utf-8',
      success: () => {
        wx.openDocument({
          filePath,
          fileType: 'csv',
          success: () => resolve({ code: 0, filePath }),
          fail: () => {
            wx.showToast({ title: '文件已保存', icon: 'success', duration: 2000 })
            resolve({ code: 0, filePath })
          }
        })
      },
      fail: (err) => {
        wx.showToast({ title: '导出失败', icon: 'none' })
        reject(err)
      }
    })
  })
}

// 活动状态
function getActivityStatus(activity) {
  const now = new Date()
  const start = new Date(activity.startDate)
  const end = new Date(activity.endDate)
  if (now < start) return { text: '未开始', class: 'status-waiting', value: 'waiting' }
  if (now > end) return { text: '已结束', class: 'status-ended', value: 'ended' }
  return { text: '进行中', class: 'status-active', value: 'active' }
}

// 获取位置
function getLocation() {
  return new Promise((resolve) => {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => resolve({ code: 0, data: res }),
      fail: () => {
        wx.getLocation({
          type: 'gcj02',
          isHighAccuracy: true,
          success: (res) => resolve({ code: 0, data: res }),
          fail: () => resolve({ code: -1, message: '位置获取失败' })
        })
      }
    })
  })
}

// 微信运动授权检查
function checkWeRunAuth() {
  return new Promise((resolve) => {
    wx.getSetting({
      success: (res) => resolve({ authorized: !!res.authSetting['scope.werun'] }),
      fail: () => resolve({ authorized: false })
    })
  })
}

// 请求微信运动授权
function requestWeRunAuth() {
  return new Promise((resolve) => {
    wx.getWeRunData({
      success: () => resolve({ code: 0, authorized: true }),
      fail: (err) => {
        if (err.errMsg && err.errMsg.includes('auth deny')) {
          wx.showModal({
            title: '需要授权',
            content: '请在「设置」→「授权管理」中开启「微信运动」权限',
            confirmText: '去设置'
          }).then(r => { if (r.confirm) wx.openSetting() })
        }
        resolve({ code: -1, message: '授权失败' })
      }
    })
  })
}

// 获取微信运动步数
function getWeRunData() {
  return new Promise((resolve) => {
    wx.getWeRunData({
      success: (res) => {
        const stepInfoList = res.data?.stepInfoList || []
        const today = stepInfoList[stepInfoList.length - 1]
        resolve({
          code: 0,
          data: {
            todayStep: today?.step || 0,
            todayKm: stepToKm(today?.step || 0),
            stepList: stepInfoList
          }
        })
      },
      fail: () => resolve({ code: -1, message: '未授权微信运动' })
    })
  })
}

module.exports = {
  callFunction,
  ensureUser, getUserStats,
  createActivity, getActivities, getActivityDetail, deleteActivity, joinActivity,
  getLeaderboard,
  syncSteps,
  doCheckin, getCheckins,
  stepToKm, formatDate, formatDateTime, formatStep,
  exportCSV, getActivityStatus, getLocation,
  checkWeRunAuth, requestWeRunAuth, getWeRunData,
}
