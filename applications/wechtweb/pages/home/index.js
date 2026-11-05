/**
 * 首页 - 真实微信API驱动
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    isLoggedIn: false,
    loading: true,
    currentDate: '',
    todayStep: 0,
    todayKm: '0.00',
    activityList: [],
    offline: false,
  },

  onLoad() {
    this.setCurrentDate()
  },

  onShow() {
    this.init()
  },

  onPullDownRefresh() {
    this.init()
    wx.stopPullDownRefresh()
  },

  init() {
    this.setData({ loading: true })
    const isLoggedIn = app.checkLoginStatus()
    this.setData({ isLoggedIn })

    if (!isLoggedIn) {
      app.silentLogin().then(result => {
        this.setData({ isLoggedIn: result.code === 0 })
        if (result.code === 0) this.loadData()
        else this.setData({ loading: false })
      })
    } else {
      this.loadData()
    }
  },

  setCurrentDate() {
    const now = new Date()
    const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    const dateStr = `${now.getFullYear()}年${(now.getMonth()+1).toString().padStart(2,'0')}月${now.getDate().toString().padStart(2,'0')}日 ${weekdays[now.getDay()]}`
    this.setData({ currentDate: dateStr })
  },

  async loadData() {
    // 并行加载步数和活动列表
    await Promise.all([
      this.loadStepData(),
      this.loadActivityList(),
    ])
    this.setData({ loading: false })
  },

  async loadStepData() {
    // 尝试获取真实步数
    const result = await app.getWeRunData()
    if (result.code === 0) {
      this.setData({
        todayStep: result.data.todayStep,
        todayKm: result.data.todayKm,
        offline: false,
      })
      wx.setStorageSync('todayStep', result.data.todayStep)
    } else {
      // 读取缓存
      const cached = wx.getStorageSync('todayStep')
      this.setData({
        todayStep: cached || 0,
        todayKm: app.stepToKm(cached || 0),
        offline: true,
      })
    }
  },

  async loadActivityList() {
    const result = await api.get('/api/activities')
    if (result.offline) {
      this.setData({ offline: true })
      return
    }
    if (result.code === 0) {
      this.setData({ activityList: result.data || [] })
    }
  },

  // 同步步数
  async refreshSteps() {
    const result = await app.refreshSteps()
    if (result.code === 0) {
      const werun = await app.getWeRunData()
      if (werun.code === 0) {
        this.setData({
          todayStep: werun.data.todayStep,
          todayKm: werun.data.todayKm,
        })
      }
    }
  },

  // 跳转创建
  goCreateActivity(e) {
    const type = e.currentTarget.dataset.type
    if (!this.data.isLoggedIn) {
      app.silentLogin().then(result => {
        if (result.code === 0) {
          this.setData({ isLoggedIn: true })
          wx.navigateTo({ url: `/pages/create/index?type=${type}` })
        }
      })
      return
    }
    wx.navigateTo({ url: `/pages/create/index?type=${type}` })
  },

  // 跳转活动详情
  goActivityDetail(e) {
    const id = e.currentTarget.dataset.id
    wx.navigateTo({ url: `/pages/activity/index?id=${id}` })
  },

  onShareAppMessage() {
    return {
      title: '2026健步行挑战赛 - 每日步数排行榜',
      path: '/pages/home/index'
    }
  },
})
