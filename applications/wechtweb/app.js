/**
 * 健步行微信小程序 - 根实例
 * 集成微信真实登录 + 步数获取 + 活动管理
 */
const api = require('./utils/api.js')

App({
  globalData: {
    userInfo: null,
    token: '',
    isLoggedIn: false,
    todayStep: 0,
    todayKm: '0.00',
    lastSyncTime: null,
  },

  onLaunch() {
    // 1. 检查登录状态
    this.checkLoginStatus()

    // 2. 启动时静默同步步数（如果已登录）
    if (this.globalData.isLoggedIn) {
      this.autoSyncSteps()
    }
  },

  // ============ 登录管理 ============

  // 检查登录状态
  checkLoginStatus() {
    const token = wx.getStorageSync('token')
    const userInfo = wx.getStorageSync('userInfo')
    if (token && userInfo) {
      this.globalData.token = token
      this.globalData.userInfo = userInfo
      this.globalData.isLoggedIn = true
      return true
    }
    return false
  },

  // 微信一键登录（静默，自动调用）
  async silentLogin() {
    return new Promise(async (resolve) => {
      // 已有token，验证是否有效
      if (this.globalData.token) {
        try {
          const res = await api.get('/api/user/info')
          if (res.code === 0) {
            this.globalData.isLoggedIn = true
            resolve({ code: 0, message: '已登录' })
            return
          }
        } catch (e) {
          // token无效，清除
        }
      }

      // 无token或失效，执行微信登录
      wx.showLoading({ title: '登录中...', mask: true })
      const result = await api.wechatLogin()
      wx.hideLoading()

      if (result.code === 0) {
        this.globalData.userInfo = result.data.user
        this.globalData.token = result.data.token
        this.globalData.isLoggedIn = true
        resolve({ code: 0, message: '登录成功' })
      } else {
        this.globalData.isLoggedIn = false
        resolve({ code: -1, message: result.message || '登录失败' })
      }
    })
  },

  // 确保已登录（未登录则弹出登录）
  async ensureLogin() {
    if (this.globalData.isLoggedIn) return { code: 0 }

    // 检查是否有本地缓存
    if (!this.globalData.token) {
      return await this.silentLogin()
    }

    return { code: 0 }
  },

  // 退出登录
  logout() {
    wx.removeStorageSync('token')
    wx.removeStorageSync('userInfo')
    wx.removeStorageSync('todayStep')
    this.globalData.token = ''
    this.globalData.userInfo = null
    this.globalData.isLoggedIn = false
    this.globalData.todayStep = 0
    wx.showToast({ title: '已退出登录', icon: 'success' })
  },

  // ============ 步数管理 ============

  // 自动同步步数（静默，不弹窗）
  async autoSyncSteps() {
    try {
      // 1. 先获取微信运动真实数据
      const werun = await this.getWeRunData()
      if (werun.code !== 0) return

      const todayStep = werun.data.todayStep
      this.globalData.todayStep = todayStep
      this.globalData.todayKm = this.stepToKm(todayStep)

      // 2. 尝试上报后端（失败不影响使用）
      try {
        await api.syncWeRunSteps()
      } catch (e) {
        console.log('步数上报失败（离线模式）:', e)
      }

      wx.setStorageSync('todayStep', todayStep)
    } catch (e) {
      console.error('自动同步步数失败:', e)
    }
  },

  // 获取微信运动真实步数
  getWeRunData() {
    return new Promise((resolve) => {
      wx.getWeRunData({
        success: (res) => {
          const stepInfoList = res.data?.stepInfoList || []
          const today = stepInfoList[stepInfoList.length - 1]
          resolve({
            code: 0,
            data: {
              todayStep: today?.step || 0,
              todayKm: this.stepToKm(today?.step || 0),
              stepList: stepInfoList
            }
          })
        },
        fail: () => resolve({ code: -1, message: '未授权微信运动' })
      })
    })
  },

  // 手动刷新步数（带UI）
  async refreshSteps() {
    const result = await api.syncStepsWithUI()
    if (result.code === 0) {
      const werun = await this.getWeRunData()
      if (werun.code === 0) {
        this.globalData.todayStep = werun.data.todayStep
        this.globalData.todayKm = werun.data.todayKm
        wx.setStorageSync('todayStep', werun.data.todayStep)
      }
    }
    return result
  },

  // 检查并请求微信运动授权
  checkWeRunAuth() {
    return api.checkWeRunAuth()
  },

  // 请求授权
  async requestWeRunAuth() {
    const result = await api.requestWeRunAuth()
    if (result.code === 0) {
      await this.autoSyncSteps()
    }
    return result
  },

  // ============ 工具函数 ============

  stepToKm(steps) {
    return ((steps * 0.7) / 1000).toFixed(2)
  },

  formatDate(date) {
    const d = date instanceof Date ? date : new Date(date)
    return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
  },

  formatDateTime(date) {
    const d = date instanceof Date ? date : new Date(date)
    return `${this.formatDate(d)} ${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}`
  },

  // 步数格式化（万以上显示万）
  formatStep(step) {
    if (step >= 10000) {
      return (step / 10000).toFixed(1) + '万'
    }
    return step.toLocaleString()
  },

  // 获取状态
  getActivityStatus(activity) {
    const now = new Date()
    const start = new Date(activity.start_date || activity.startDate)
    const end = new Date(activity.end_date || activity.endDate)
    if (now < start) return { text: '未开始', class: 'status-waiting', value: 'waiting' }
    if (now > end) return { text: '已结束', class: 'status-ended', value: 'ended' }
    return { text: '进行中', class: 'status-active', value: 'active' }
  },
})

// 挂载到全局，方便各页面调用
const apiModule = require('./utils/api.js')
App.api = apiModule
