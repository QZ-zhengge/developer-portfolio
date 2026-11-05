/**
 * 我的页面 - 真实API驱动
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    isLoggedIn: false,
    loading: true,
    userInfo: null,
    // 步数（真实）
    todayStep: 0,
    todayKm: '0.00',
    totalStep: 0,
    totalKm: '0.00',
    // 统计
    activityCount: 0,
    joinedCount: 0,
    checkinCount: 0,
    // 授权状态
    weRunAuthorized: false,
    locationAuthorized: false,
    // 我的活动
    myActivities: [],
  },

  onLoad() {
    this.checkLogin()
  },

  onShow() {
    if (this.data.isLoggedIn) {
      this.loadData()
    }
  },

  onPullDownRefresh() {
    this.loadData()
    wx.stopPullDownRefresh()
  },

  checkLogin() {
    const isLoggedIn = app.checkLoginStatus()
    this.setData({ isLoggedIn, userInfo: app.globalData.userInfo })
    if (isLoggedIn) {
      this.loadData()
    } else {
      this.setData({ loading: false })
    }
  },

  async loadData() {
    this.setData({ loading: true })

    // 并行加载
    const [stepResult, statsResult, actResult, authResult] = await Promise.all([
      app.getWeRunData(),
      api.get('/api/user/stats'),
      api.get('/api/activities'),
      app.checkWeRunAuth(),
    ])

    // 步数
    const todayStep = stepResult.code === 0 ? stepResult.data.todayStep : wx.getStorageSync('todayStep') || 0
    const todayKm = app.stepToKm(todayStep)

    // 统计
    const stats = statsResult.code === 0 ? statsResult.data : {}

    // 活动列表
    const activities = actResult.code === 0 ? actResult.data : []

    this.setData({
      todayStep,
      todayKm,
      totalStep: stats.totalStep || 0,
      totalKm: stats.totalKm || '0.00',
      activityCount: activities.length,
      joinedCount: stats.activityCount || 0,
      checkinCount: stats.checkinCount || 0,
      myActivities: activities,
      weRunAuthorized: authResult.code === 0 && authResult.authorized,
      loading: false,
    })
  },

  // 授权微信运动
  async authorizeWeRun() {
    const result = await app.requestWeRunAuth()
    if (result.code === 0) {
      this.setData({ weRunAuthorized: true })
      const werun = await app.getWeRunData()
      if (werun.code === 0) {
        this.setData({
          todayStep: werun.data.todayStep,
          todayKm: werun.data.todayKm,
        })
      }
    }
  },

  // 同步步数
  async syncSteps() {
    await app.refreshSteps()
    const werun = await app.getWeRunData()
    if (werun.code === 0) {
      this.setData({
        todayStep: werun.data.todayStep,
        todayKm: werun.data.todayKm,
      })
    }
  },

  // 跳转到我的活动
  goMyActivities() {
    wx.switchTab({ url: '/pages/home/index' })
  },

  // 分享小程序
  onShareAppMessage() {
    return {
      title: '健步行挑战赛 - 每日步数排行榜',
      path: '/pages/home/index'
    }
  },

  onShareTimeline() {
    return { title: '健步行挑战赛' }
  },

  // 退出登录
  logout() {
    wx.showModal({
      title: '退出登录',
      content: '确定退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          app.logout()
          this.setData({
            isLoggedIn: false,
            userInfo: null,
            todayStep: 0,
            todayKm: '0.00',
            totalStep: 0,
            totalKm: '0.00',
          })
        }
      }
    })
  },
})
