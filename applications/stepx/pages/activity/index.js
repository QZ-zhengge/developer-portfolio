/**
 * 活动详情页 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    activityId: '',
    activity: null,
    loading: true,
    topThree: [],
    groupTotalRank: [],
    isCreator: false,
    isJoined: false,
    statusInfo: null,
  },

  onLoad(options) {
    if (!options.id) {
      wx.showToast({ title: '活动不存在', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500); return
    }
    this.setData({ activityId: options.id })
    this.loadActivity()
  },

  onShow() {
    if (this.data.activityId) this.loadActivity()
  },

  onPullDownRefresh() {
    this.loadActivity()
    wx.stopPullDownRefresh()
  },

  async loadActivity() {
    this.setData({ loading: true })
    try {
      const result = await cloud.getActivityDetail(this.data.activityId)
      if (result.code === -2) {
        wx.showToast({ title: 'getActivityDetail 云函数未部署', icon: 'none', duration: 3000 })
        this.setData({ loading: false }); return
      }
      if (result.code === 0 && result.data) {
        const act = result.data
        const statusInfo = cloud.getActivityStatus(act)

        // 排行榜前三
        const rankResult = await cloud.getLeaderboard({ activityId: this.data.activityId, tab: 'today' })
        const topThree = rankResult.code === 0
          ? rankResult.data.slice(0, 3).map((item, i) => ({ ...item, rank: i + 1 }))
          : []

        // 分组总榜
        const groupResult = await cloud.getLeaderboard({ activityId: this.data.activityId, tab: 'groupTotal' })
        const groupTotalRank = groupResult.code === 0
          ? groupResult.data.map((item, i) => ({ ...item, rank: i + 1 }))
          : []

        const myOpenid = app.globalData.userInfo?._openid || ''
        this.setData({
          activity: act,
          statusInfo,
          topThree,
          groupTotalRank,
          isCreator: act._openid === myOpenid,
          isJoined: act.isJoined || false,
          loading: false,
        })
      } else {
        wx.showToast({ title: '活动不存在', icon: 'none' })
        setTimeout(() => wx.navigateBack(), 1500)
      }
    } catch (err) {
      console.error('加载活动失败:', err)
      this.setData({ loading: false })
    }
  },

  shareActivity() {
    wx.showShareMenu({ withShareTicket: true, menus: ['shareAppMessage', 'shareTimeline'] })
  },

  showQrcode() {
    wx.showModal({
      title: '📱 活动二维码',
      content: `「${this.data.activity?.title}」\n\n将此二维码发给成员扫码加入活动`,
      confirmText: '知道了',
      showCancel: false,
    })
  },

  async exportData() {
    if (!this.data.activity) return
    wx.showLoading({ title: '导出中...' })
    try {
      const rankResult = await cloud.getLeaderboard({ activityId: this.data.activityId, tab: 'total' })
      wx.hideLoading()
      if (rankResult.code === 0 && rankResult.data.length > 0) {
        const list = rankResult.data
        let csv = `活动数据 - ${this.data.activity.title}\n导出时间,${cloud.formatDateTime(new Date())}\n\n`
        csv += `排名,姓名,分组,累计步数,累计公里\n`
        list.forEach((item, i) => {
          csv += `${i+1},"${item.name}","${item.group || ''}",${item.step},${item.km}\n`
        })
        await cloud.exportCSV(csv, `activity_${this.data.activity.title}`)
      } else {
        wx.showToast({ title: '暂无数据', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '导出失败', icon: 'none' })
    }
  },

  goLeaderboard() {
    wx.navigateTo({ url: `/pages/leaderboard/index?activityId=${this.data.activityId}` })
  },
  goMap() {
    wx.navigateTo({ url: `/pages/map/index?activityId=${this.data.activityId}` })
  },
  goJoin() {
    wx.navigateTo({ url: `/pages/join/index?activityId=${this.data.activityId}` })
  },
  goCheckins() {
    wx.navigateTo({ url: `/pages/map/index?activityId=${this.data.activityId}` })
  },

  async deleteActivity() {
    const confirmed = await wx.showModal({
      title: '⚠️ 确认删除',
      content: `确定要删除「${this.data.activity.title}」吗？删除后数据无法恢复`,
      confirmColor: '#f44336',
    }).then(r => r.confirm)

    if (!confirmed) return
    wx.showLoading({ title: '删除中...' })
    const result = await cloud.deleteActivity(this.data.activityId)
    wx.hideLoading()
    if (result.code === 0) {
      wx.showToast({ title: '已删除', icon: 'success' })
      setTimeout(() => wx.navigateBack(), 1200)
    } else if (result.code === -2) {
      wx.showToast({ title: 'deleteActivity 云函数未部署', icon: 'none', duration: 3000 })
    } else {
      wx.showToast({ title: result.message || '删除失败', icon: 'none' })
    }
  },

  onShareAppMessage() {
    return {
      title: `邀请你参加「${this.data.activity?.title}」健步行活动`,
      path: `/pages/join/index?activityId=${this.data.activityId}`
    }
  },
  onShareTimeline() {
    return { title: `${this.data.activity?.title} - StepX 健步行活动` }
  },
})