/**
 * 首页 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    isLoggedIn: false,
    loading: true,
    currentDate: '',
    todayStep: 0,
    todayKm: '0.00',
    activityList: [],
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
      app.ensureLogin().then((result) => {
        if (result && result.code === -2) {
          wx.showToast({ title: '云函数未部署，请检查云开发', icon: 'none', duration: 3000 })
          this.setData({ loading: false, isLoggedIn: false })
          return
        }
        this.setData({ isLoggedIn: true })
        this.loadData()
      }).catch(() => {
        this.setData({ loading: false })
      })
    } else {
      this.loadData()
    }
  },

  setCurrentDate() {
    const now = new Date()
    const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    this.setData({
      currentDate: `${now.getFullYear()}年${(now.getMonth()+1).toString().padStart(2,'0')}月${now.getDate().toString().padStart(2,'0')}日 ${weekdays[now.getDay()]}`
    })
  },

  async loadData() {
    await Promise.all([this.loadStepData(), this.loadActivityList()])
    this.setData({ loading: false })
  },

  async loadStepData() {
    const result = await cloud.getWeRunData()
    if (result.code === 0) {
      this.setData({
        todayStep: result.data.todayStep,
        todayKm: result.data.todayKm,
      })
      wx.setStorageSync('todayStep', result.data.todayStep)
    } else {
      const cached = wx.getStorageSync('todayStep')
      this.setData({ todayStep: cached || 0, todayKm: cloud.stepToKm(cached || 0) })
    }
  },

  async loadActivityList() {
    const result = await cloud.getActivities('my')
    if (result.code === 0) {
      this.setData({ activityList: result.data || [] })
    }
  },

  async refreshSteps() {
    await app.refreshSteps()
    this.setData({
      todayStep: app.globalData.todayStep,
      todayKm: app.globalData.todayKm,
    })
  },

  goCreateActivity(e) {
    const type = e.currentTarget.dataset.type
    if (!this.data.isLoggedIn) {
      app.ensureLogin().then(() => {
        this.setData({ isLoggedIn: true })
        wx.navigateTo({ url: `/pages/create/index?type=${type}` })
      })
      return
    }
    wx.navigateTo({ url: `/pages/create/index?type=${type}` })
  },

  goActivityDetail(e) {
    wx.navigateTo({ url: `/pages/activity/index?id=${e.currentTarget.dataset.id}` })
  },

  onShareAppMessage() {
    return {
      title: 'StepX 健步行 - 每日步数排行榜',
      path: '/pages/home/index'
    }
  },
})