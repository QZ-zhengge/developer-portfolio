/**
 * 地图打卡页 - 真实API驱动
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    activityId: '',
    activity: null,
    loading: true,
    checkpoints: [],
    markers: [],
    // 用户当前位置
    userLatitude: 0,
    userLongitude: 0,
    // 今日步数（真实）
    todayStep: 0,
    todayKm: '0.00',
    // 打卡状态
    completedCount: 0,
    progressPercent: 0,
    canCheckIn: false,
    // 地图状态
    latitude: 31.2304,
    longitude: 121.4737,
    scale: 13,
    // 打卡记录
    checkinList: [],
  },

  onLoad(options) {
    if (options.activityId) {
      this.setData({ activityId: parseInt(options.activityId) })
    }
    this.getCurrentLocation()
    this.loadData()
  },

  onShow() {
    if (this.data.activityId) {
      this.loadData()
    }
  },

  onPullDownRefresh() {
    this.loadData()
    wx.stopPullDownRefresh()
  },

  // 获取当前位置
  getCurrentLocation() {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => {
        this.setData({
          userLatitude: res.latitude,
          userLongitude: res.longitude,
          latitude: res.latitude,
          longitude: res.longitude,
        })
      },
      fail: () => {
        wx.showToast({ title: '请开启位置权限', icon: 'none' })
      }
    })
  },

  async loadData() {
    this.setData({ loading: true })

    // 并行加载：活动详情 + 今日步数 + 打卡记录
    const [actResult, stepResult, checkinResult] = await Promise.all([
      api.get(`/api/activities/${this.data.activityId}`),
      app.getWeRunData(),
      api.get(`/api/checkins/${this.data.activityId}`),
    ])

    if (actResult.code === 0 && actResult.data) {
      const act = actResult.data
      const checkpoints = act.checkpoints || []

      // 获取打卡记录
      const checkinRecords = checkinResult.code === 0 ? checkinResult.data : []
      const checkedIds = new Set(checkinRecords.map(c => c.checkpoint_id))

      // 合并打卡状态
      const checkpointsWithStatus = checkpoints.map(cp => ({
        ...cp,
        completed: checkedIds.has(cp.id),
      }))

      const completedCount = checkpointsWithStatus.filter(cp => cp.completed).length
      const progressPercent = checkpoints.length > 0
        ? Math.round(completedCount / checkpoints.length * 100)
        : 0
      const canCheckIn = checkpointsWithStatus.some(cp => !cp.completed)

      // 生成地图标记
      const markers = checkpointsWithStatus.map((cp, index) => ({
        id: cp.id,
        latitude: cp.latitude,
        longitude: cp.longitude,
        width: 36,
        height: 36,
        iconPath: cp.completed ? '/images/marker-active.png' : '/images/marker.png',
        callout: {
          content: `${cp.name}\n${cp.targetKm > 0 ? cp.targetKm + 'km' : '起点'}${cp.completed ? ' ✓' : ''}`,
          color: '#333',
          fontSize: 12,
          borderRadius: 8,
          padding: 8,
          display: 'ALWAYS',
          bgColor: cp.completed ? '#E8F5E9' : '#fff'
        }
      }))

      // 今日步数
      const todayStep = stepResult.code === 0 ? stepResult.data.todayStep : wx.getStorageSync('todayStep') || 0
      const todayKm = app.stepToKm(todayStep)

      // 调整地图中心
      const nearest = checkpointsWithStatus.find(cp => !cp.completed)
      if (nearest) {
        this.setData({ latitude: nearest.latitude, longitude: nearest.longitude, scale: 13 })
      }

      this.setData({
        activity: act,
        checkpoints: checkpointsWithStatus,
        markers,
        completedCount,
        progressPercent,
        canCheckIn,
        todayStep,
        todayKm,
        checkinList: checkinRecords,
        loading: false,
      })
    } else {
      this.setData({ loading: false })
      wx.showToast({ title: '活动不存在', icon: 'none' })
    }
  },

  // 标记点击
  onMarkerTap(e) {
    const markerId = e.detail.markerId
    const cp = this.data.checkpoints.find(c => c.id === markerId)
    if (!cp) return
    wx.showModal({
      title: cp.name,
      content: `目标：${cp.targetKm}km\n状态：${cp.completed ? '已打卡 ✓' : '未打卡'}`,
      confirmText: cp.completed ? '知道了' : '去打卡',
      cancelText: '关闭',
      success: (res) => {
        if (res.confirm && !cp.completed) {
          this.confirmCheckIn(cp)
        }
      }
    })
  },

  // 确认打卡
  async confirmCheckIn(cp) {
    const { userLatitude, userLongitude, todayKm } = this.data
    if (!userLatitude || !userLongitude) {
      wx.showToast({ title: '无法获取位置', icon: 'none' })
      return
    }

    wx.showModal({
      title: '🎯 确认打卡',
      content: `打卡点：${cp.name}\n当前位置：${userLatitude.toFixed(4)}, ${userLongitude.toFixed(4)}\n当前里程：${todayKm}km`,
      confirmText: '确认打卡',
      success: async (res) => {
        if (!res.confirm) return
        await this.doCheckIn(cp)
      }
    })
  },

  async doCheckIn(cp) {
    wx.showLoading({ title: '打卡中...', mask: true })
    try {
      const result = await api.post('/api/checkins', {
        activityId: this.data.activityId,
        checkpointId: cp.id,
        checkpointName: cp.name,
        latitude: this.data.userLatitude,
        longitude: this.data.userLongitude,
        totalKm: this.data.todayKm,
      })
      wx.hideLoading()

      if (result.code === 0) {
        wx.showToast({ title: `🎉 ${cp.name} 打卡成功！`, icon: 'success', duration: 2000 })
        // 刷新数据
        this.loadData()
      } else {
        wx.showToast({ title: result.message || '打卡失败', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '网络错误', icon: 'none' })
    }
  },

  // 查看打卡记录
  viewCheckInHistory() {
    if (this.data.checkinList.length === 0) {
      wx.showToast({ title: '暂无打卡记录', icon: 'none' })
      return
    }
    const records = this.data.checkinList.map(c =>
      `✅ ${c.checkpoint_name} - ${new Date(c.checked_at).toLocaleString('zh-CN')}`
    ).join('\n')
    wx.showModal({
      title: '📍 打卡记录',
      content: records,
      showCancel: false,
      confirmText: '知道了'
    })
  },

  // 刷新位置
  refreshLocation() {
    this.getCurrentLocation()
    wx.showToast({ title: '已刷新位置', icon: 'success' })
  },

  onShareAppMessage() {
    return {
      title: `${this.data.activity?.title} - 地图打卡`,
      path: `/pages/map/index?activityId=${this.data.activityId}`
    }
  },
})
