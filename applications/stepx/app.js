/**
 * StepX - 小程序根实例（微信云开发版）
 * 无需自建服务器，所有数据存储在微信云数据库
 */

App({
  globalData: {
    userInfo: null,
    isLoggedIn: false,
    todayStep: 0,
    todayKm: '0.00',
    lastSyncTime: null,
  },

  onLaunch() {
    // 初始化云开发（必须最先执行）
    if (!wx.cloud) {
      console.error('请使用 2.2.3 或以上的基础库以使用云能力')
      return
    }
    wx.cloud.init({
      env: 'cloud1-d3gvyopmb2d8acb39',   // ← 替换为你的云环境ID
      traceUser: true,
    })

    // 必须在 wx.cloud.init() 之后才能加载 cloud.js
    const cloud = require('./utils/cloud.js')
    this.globalData.cloud = cloud

    // 静默登录
    this._silentLogin()
  },

  // ============ 内部辅助 ============
  get cloud() {
    return this.globalData.cloud
  },

  // ============ 登录管理 ============

  /** 对外暴露的登录方法（页面调用） */
  async ensureLogin() {
    const cloud = this.globalData.cloud
    try {
      const result = await cloud.ensureUser()
      if (result.code === 0 && result.data) {
        this.globalData.userInfo = result.data
        this.globalData.isLoggedIn = true
        wx.setStorageSync('userInfo', result.data)
        this._autoSyncSteps()
        return { code: 0 }
      }
      return { code: -1, message: result.message }
    } catch (e) {
      console.error('静默登录失败:', e)
      return { code: -1, message: '登录失败' }
    }
  },

  async _silentLogin() {
    // onLaunch 时自动调用，不阻塞
    this.ensureLogin()
  },

  async _autoSyncSteps() {
    const cloud = this.globalData.cloud
    try {
      const werun = await cloud.getWeRunData()
      if (werun.code !== 0) {
        console.log('获取微信运动步数失败:', werun.message)
        return
      }
      this.globalData.todayStep = werun.data.todayStep
      this.globalData.todayKm = werun.data.todayKm
      wx.setStorageSync('todayStep', werun.data.todayStep)
      const syncRes = await cloud.syncSteps(werun.data.stepList)
      if (syncRes.code === 0) {
        console.log('步数同步成功，今日步数:', werun.data.todayStep)
      } else if (syncRes.code === -2) {
        console.warn('syncSteps 云函数未部署，步数仅本地缓存')
      } else {
        console.warn('步数同步失败:', syncRes.message)
      }
    } catch (e) {
      console.log('步数同步失败:', e)
    }
  },

  logout() {
    wx.removeStorageSync('userInfo')
    wx.removeStorageSync('todayStep')
    this.globalData.userInfo = null
    this.globalData.isLoggedIn = false
    this.globalData.todayStep = 0
    wx.showToast({ title: '已退出登录', icon: 'success' })
  },

  checkLoginStatus() {
    const userInfo = wx.getStorageSync('userInfo')
    if (userInfo) {
      this.globalData.userInfo = userInfo
      this.globalData.isLoggedIn = true
    }
    return this.globalData.isLoggedIn
  },

  // ============ 步数管理 ============

  async refreshSteps() {
    const cloud = this.globalData.cloud
    try {
      const werun = await cloud.getWeRunData()
      if (werun.code === 0) {
        this.globalData.todayStep = werun.data.todayStep
        this.globalData.todayKm = werun.data.todayKm
        wx.setStorageSync('todayStep', werun.data.todayStep)
        await cloud.syncSteps(werun.data.stepList)
        wx.showToast({ title: '步数已同步', icon: 'success' })
        return { code: 0 }
      }
      return { code: -1, message: werun.message }
    } catch (e) {
      return { code: -1, message: '同步失败' }
    }
  },

  getWeRunData() {
    return this.globalData.cloud.getWeRunData()
  },

  checkWeRunAuth() {
    return this.globalData.cloud.checkWeRunAuth()
  },

  async requestWeRunAuth() {
    const result = await this.globalData.cloud.requestWeRunAuth()
    if (result.code === 0) await this._autoSyncSteps()
    return result
  },

  // ============ 工具函数 ============

  getActivityStatus(activity) {
    return this.globalData.cloud.getActivityStatus(activity)
  },
})