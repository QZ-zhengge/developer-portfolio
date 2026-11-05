/**
 * 我的页面 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    isLoggedIn: false,
    loading: true,
    userInfo: null,
    todayStep: 0,
    todayKm: '0.00',
    totalStep: 0,
    totalKm: '0.00',
    activityCount: 0,
    joinedCount: 0,
    checkinCount: 0,
    weRunAuthorized: false,
    myActivities: [],
    hasAuth: false,
  },

  onLoad() { this.checkLogin() },

  onShow() {
    if (this.data.isLoggedIn) this.loadData()
  },

  onPullDownRefresh() {
    this.loadData()
    wx.stopPullDownRefresh()
  },

  checkLogin() {
    const isLoggedIn = app.checkLoginStatus()
    this.setData({ isLoggedIn, userInfo: app.globalData.userInfo })
    if (isLoggedIn) this.loadData()
    else this.setData({ loading: false })
  },

  async loadData() {
    this.setData({ loading: true })

    const [stepResult, actResult, authResult] = await Promise.all([
      cloud.getWeRunData(),
      cloud.getActivities('my'),
      cloud.checkWeRunAuth(),
    ])

    const todayStep = stepResult.code === 0 ? stepResult.data.todayStep : wx.getStorageSync('todayStep') || 0
    const todayKm = cloud.stepToKm(todayStep)
    const activities = actResult.code === 0 ? actResult.data : []

    this.setData({
      todayStep,
      todayKm,
      totalStep: app.globalData.userInfo?.totalStep || 0,
      totalKm: cloud.stepToKm(app.globalData.userInfo?.totalStep || 0),
      activityCount: activities.length,
      joinedCount: activities.length,
      checkinCount: app.globalData.userInfo?.checkinCount || 0,
      myActivities: activities,
      weRunAuthorized: authResult.authorized || false,
      hasAuth: authResult.authorized || false,
      loading: false,
    })
  },

  async authorizeWeRun() {
    const result = await app.requestWeRunAuth()
    if (result.code === 0) {
      this.setData({ weRunAuthorized: true, hasAuth: true })
      const werun = await cloud.getWeRunData()
      if (werun.code === 0) {
        this.setData({ todayStep: werun.data.todayStep, todayKm: werun.data.todayKm })
      }
    }
  },

  async syncSteps() {
    await app.refreshSteps()
    this.setData({ todayStep: app.globalData.todayStep, todayKm: app.globalData.todayKm })
  },

  goMyActivities() { wx.switchTab({ url: '/pages/home/index' }) },
  goMyCheckin() { wx.showToast({ title: '打卡记录在活动详情中查看', icon: 'none' }) },
  goMyQrcode() { wx.showToast({ title: '功能开发中', icon: 'none' }) },

  clearData() {
    wx.showModal({
      title: '清除本地数据',
      content: '确定清除所有本地缓存数据？',
      success: (res) => {
        if (res.confirm) {
          wx.clearStorageSync()
          wx.showToast({ title: '已清除', icon: 'success' })
        }
      }
    })
  },

  onShareAppMessage() {
    return { title: 'StepX 健步行挑战赛', path: '/pages/home/index' }
  },
  onShareTimeline() {
    return { title: 'StepX 健步行挑战赛' }
  },

  logout() {
    wx.showModal({
      title: '退出登录',
      content: '确定退出登录吗？',
      success: (res) => {
        if (res.confirm) {
          app.logout()
          this.setData({ isLoggedIn: false, userInfo: null, todayStep: 0, todayKm: '0.00', totalStep: 0, totalKm: '0.00' })
        }
      }
    })
  },
})