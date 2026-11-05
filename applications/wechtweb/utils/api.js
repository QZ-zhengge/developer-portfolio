/**
 * 健步行小程序 - API 网络请求模块
 * 自动处理微信登录、Token 管理、真实步数获取
 */

const API_BASE = 'http://localhost:3000'

// 获取本地存储的token
function getToken() {
  return wx.getStorageSync('token') || ''
}

// 请求封装
function request(url, method = 'GET', data = {}) {
  return new Promise((resolve, reject) => {
    const token = getToken()
    const header = {
      'Content-Type': 'application/json',
    }
    if (token) {
      header['Authorization'] = `Bearer ${token}`
    }

    wx.request({
      url: API_BASE + url,
      method,
      data,
      header,
      timeout: 15000,
      success: (res) => {
        if (res.statusCode === 401) {
          // Token过期，清除并尝试静默登录
          wx.removeStorageSync('token')
          wx.removeStorageSync('userInfo')
          resolve({ code: 401, message: '请重新登录' })
          return
        }
        resolve(res.data)
      },
      fail: (err) => {
        // 网络错误，返回离线模式提示
        console.error('API请求失败:', err)
        resolve({ code: -1, message: '网络不可用（离线模式）', offline: true })
      }
    })
  })
}

// GET请求
function get(url, params = {}) {
  const query = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`)
    .join('')
  const fullUrl = query ? `${url}?${query}` : url
  return request(fullUrl, 'GET')
}

// POST请求
function post(url, data) {
  return request(url, 'POST', data)
}

// PUT请求
function put(url, data) {
  return request(url, 'PUT', data)
}

// DELETE请求
function del(url) {
  return request(url, 'DELETE')
}

// ============ 公开 API ============

// 微信登录
async function wechatLogin() {
  return new Promise((resolve) => {
    // 1. 获取 code
    wx.login({
      success: async (res) => {
        if (!res.code) {
          resolve({ code: -1, message: '获取code失败' })
          return
        }
        // 2. 发送到后端换取 openid + token
        const result = await post('/api/wechat/login', { code: res.code })
        if (result.code === 0) {
          wx.setStorageSync('token', result.data.token)
          wx.setStorageSync('userInfo', result.data.user)
          // 保存用户ID
          if (result.data.user?.id) {
            wx.setStorageSync('userId', result.data.user.id)
          }
          resolve({ code: 0, data: result.data })
        } else {
          resolve({ code: -1, message: result.message || '登录失败' })
        }
      },
      fail: () => {
        resolve({ code: -1, message: '微信登录失败' })
      }
    })
  })
}

// 获取真实微信运动步数（仅同步到本地，不上传）
async function getRealWeRunSteps() {
  return new Promise((resolve) => {
    wx.getWeRunData({
      success: (res) => {
        // res.encryptedData 和 res.iv 需要后端解密
        // 小程序端可先取缓存的步数作为展示
        const stepInfoList = res.data?.stepInfoList || []
        const today = stepInfoList[stepInfoList.length - 1]
        resolve({
          code: 0,
          data: {
            todayStep: today?.step || 0,
            stepList: stepInfoList,
          }
        })
      },
      fail: () => {
        resolve({ code: -1, message: '未授权微信运动' })
      }
    })
  })
}

// 获取并同步步数（真实步数 + 上报后端）
async function syncWeRunSteps() {
  return new Promise((resolve) => {
    wx.getWeRunData({
      success: async (res) => {
        const stepInfoList = res.data?.stepInfoList || []
        if (stepInfoList.length === 0) {
          resolve({ code: -1, message: '无步数数据' })
          return
        }
        // 步数记录格式化
        const steps = stepInfoList.map(item => ({
          date: item.timestamp
            ? new Date(item.timestamp).toISOString().split('T')[0]
            : item.date,
          step: item.step
        }))
        // 上报到后端
        const result = await post('/api/steps/sync', { steps })
        resolve({ code: 0, data: { count: steps.length }, syncResult: result })
      },
      fail: () => {
        resolve({ code: -1, message: '未授权微信运动' })
      }
    })
  })
}

// 同步步数（用户手动触发，带弹窗）
async function syncStepsWithUI() {
  // 先检查授权
  const authRes = await checkWeRunAuth()
  if (!authRes.authorized) {
    return authRes
  }

  wx.showLoading({ title: '同步步数中...' })
  const result = await syncWeRunSteps()
  wx.hideLoading()

  if (result.code === 0) {
    wx.showToast({ title: `已同步${result.data.count}天`, icon: 'success' })
  } else {
    wx.showToast({ title: result.message || '同步失败', icon: 'none' })
  }
  return result
}

// 检查微信运动授权状态
function checkWeRunAuth() {
  return new Promise((resolve) => {
    wx.getSetting({
      success: (res) => {
        const authorized = !!res.authSetting['scope.werun']
        resolve({ code: 0, authorized })
      },
      fail: () => {
        resolve({ code: -1, authorized: false })
      }
    })
  })
}

// 请求微信运动授权
function requestWeRunAuth() {
  return new Promise((resolve) => {
    wx.getWeRunData({
      success: () => resolve({ code: 0, authorized: true }),
      fail: (err) => {
        // 用户拒绝或未授权，引导开启
        if (err.errMsg && err.errMsg.includes('auth deny')) {
          wx.showModal({
            title: '需要授权',
            content: '请在「设置」→「授权管理」中开启「微信运动」权限',
            confirmText: '去设置'
          }).then(r => {
            if (r.confirm) wx.openSetting()
          })
        }
        resolve({ code: -1, message: '授权失败' })
      }
    })
  })
}

// 获取用户当前位置
function getLocation() {
  return new Promise((resolve) => {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => resolve({ code: 0, data: res }),
      fail: () => {
        // 尝试再次获取（带弹窗）
        wx.getLocation({
          type: 'gcj02',
          isHighAccuracy: true,
          success: (res) => resolve({ code: 0, data: res }),
          fail: () => resolve({ code: -1, message: '位置获取失败，请开启位置权限' })
        })
      }
    })
  })
}

// ============ 导出模块 ============

// 导出排行榜CSV到文件
function exportCSV(content, filename) {
  return new Promise((resolve, reject) => {
    const filePath = `${wx.env.USER_DATA_PATH}/${filename}_${Date.now()}.csv`
    const fs = wx.getFileSystemManager()
    fs.writeFile({
      filePath,
      data: '\ufeff' + content, // BOM for Excel
      encoding: 'utf-8',
      success: () => {
        // 打开文件
        wx.openDocument({
          filePath,
          fileType: 'csv',
          success: () => resolve({ code: 0, filePath }),
          fail: () => {
            // 无法打开则尝试分享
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

// ============ 工具函数 ============

function stepToKm(steps) {
  return ((steps * 0.7) / 1000).toFixed(2)
}

function formatDate(date) {
  const d = date instanceof Date ? date : new Date(date)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
}

function formatDateTime(date) {
  const d = date instanceof Date ? date : new Date(date)
  return `${formatDate(d)} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
}

// ============ 导出所有 API ============
module.exports = {
  API_BASE,
  get, post, put, del,
  wechatLogin,
  getRealWeRunSteps,
  syncWeRunSteps,
  syncStepsWithUI,
  checkWeRunAuth,
  requestWeRunAuth,
  getLocation,
  exportCSV,
  stepToKm,
  formatDate,
  formatDateTime,
}
