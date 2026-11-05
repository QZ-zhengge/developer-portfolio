/**
 * 活动详情页 - 真实API驱动
 */
const api = require('../../utils/api.js')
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
    userInfo: null,
  },

  onLoad(options) {
    const id = options.id
    if (!id) {
      wx.showToast({ title: '活动不存在', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500)
      return
    }
    this.setData({ activityId: parseInt(id) })
    this.loadActivity()
  },

  onShow() {
    if (this.data.activityId) {
      this.loadActivity()
    }
  },

  onPullDownRefresh() {
    this.loadActivity()
    wx.stopPullDownRefresh()
  },

  async loadActivity() {
    this.setData({ loading: true })
    try {
      const result = await api.get(`/api/activities/${this.data.activityId}`)
      if (result.code === 0 && result.data) {
        const act = result.data
        const statusInfo = app.getActivityStatus(act)
        // 排行榜前三名
        const rankResult = await api.get(`/api/activities/${this.data.activityId}/rank`, { tab: 'today' })
        const topThree = rankResult.code === 0 ? rankResult.data.slice(0, 3) : []
        // 分组总榜
        const groupResult = await api.get(`/api/activities/${this.data.activityId}/group-rank`)
        const groupTotalRank = groupResult.code === 0 ? groupResult.data : []

        this.setData({
          activity: act,
          statusInfo,
          topThree,
          groupTotalRank,
          isCreator: act.isCreator,
          isJoined: act.isJoined,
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

  // 分享活动（转发）
  shareActivity() {
    wx.showShareMenu({
      withShareTicket: true,
      menus: ['shareAppMessage', 'shareTimeline']
    })
  },

  // 显示小程序码
  showQrcode() {
    wx.showModal({
      title: '📱 活动二维码',
      content: `「${this.data.activity?.title}」\n\n将此二维码发给成员扫码加入活动`,
      confirmText: '知道了',
      showCancel: false,
    })
  },

  // 导出数据
  async exportData() {
    if (!this.data.activity) return
    wx.showLoading({ title: '导出中...' })
    try {
      const result = await api.get(`/api/activities/${this.data.activityId}/export`)
      wx.hideLoading()
      if (result.data) {
        await api.exportCSV(result.data, `activity_${this.data.activity.title}`)
      } else {
        wx.showToast({ title: '导出失败', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '导出失败', icon: 'none' })
    }
  },

  // 跳转排行榜
  goLeaderboard() {
    wx.navigateTo({
      url: `/pages/leaderboard/index?activityId=${this.data.activityId}`
    })
  },

  // 跳转地图打卡
  goMap() {
    wx.navigateTo({
      url: `/pages/map/index?activityId=${this.data.activityId}`
    })
  },

  // 加入活动
  goJoin() {
    wx.navigateTo({
      url: `/pages/join/index?activityId=${this.data.activityId}`
    })
  },

  // 跳转打卡记录
  goCheckins() {
    wx.navigateTo({
      url: `/pages/map/index?activityId=${this.data.activityId}`
    })
  },

  // 编辑活动
  editActivity() {
    wx.showToast({ title: '编辑功能开发中', icon: 'none' })
  },

  // 删除活动（仅创建者）
  deleteActivity() {
    wx.showModal({
      title: '⚠️ 确认删除',
      content: `确定要删除「${this.data.activity.title}」吗？删除后数据无法恢复`,
      confirmColor: '#f44336',
      success: async (res) => {
        if (!res.confirm) return
        try {
          const result = await api.del(`/api/activities/${this.data.activityId}`)
          if (result.code === 0) {
            wx.showToast({ title: '已删除', icon: 'success' })
            setTimeout(() => wx.navigateBack(), 1200)
          } else {
            wx.showToast({ title: result.message || '删除失败', icon: 'none' })
          }
        } catch (err) {
          wx.showToast({ title: '删除失败', icon: 'none' })
        }
      }
    })
  },

  onShareAppMessage() {
    return {
      title: `邀请你参加「${this.data.activity?.title}」健步行活动`,
      path: `/pages/join/index?activityId=${this.data.activityId}`
    }
  },

  onShareTimeline() {
    return {
      title: `${this.data.activity?.title} - 健步行活动`,
    }
  },
})
