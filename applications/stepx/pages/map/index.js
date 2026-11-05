/**
 * 地图打卡页 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    activityId: '',
    activity: null,
    loading: true,
    checkpoints: [],
    markers: [],
    userLatitude: 0,
    userLongitude: 0,
    todayStep: 0,
    todayKm: '0.00',
    completedCount: 0,
    progressPercent: 0,
    canCheckIn: false,
    latitude: 31.2304,
    longitude: 121.4737,
    scale: 13,
    checkinList: [],
  },

  onLoad(options) {
    if (options.activityId) this.setData({ activityId: options.activityId })
    this.getCurrentLocation()
    this.loadData()
  },

  onShow() {
    if (this.data.activityId) this.loadData()
  },

  onPullDownRefresh() {
    this.loadData()
    wx.stopPullDownRefresh()
  },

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
      fail: () => { wx.showToast({ title: '请开启位置权限', icon: 'none' }) }
    })
  },

  async loadData() {
    this.setData({ loading: true })

    const [actResult, stepResult] = await Promise.all([
      cloud.getActivityDetail(this.data.activityId),
      cloud.getWeRunData(),
    ])

    if (actResult.code === -2) {
      wx.showToast({ title: 'getActivityDetail 云函数未部署', icon: 'none', duration: 3000 })
      this.setData({ loading: false }); return
    }
    if (actResult.code !== 0 || !actResult.data) {
      wx.showToast({ title: '活动加载失败', icon: 'none' })
      this.setData({ loading: false }); return
    }

    const act = actResult.data
    const checkpoints = act.checkpoints || []
    const checkinRecords = act.checkins || []

    // 打卡记录里 checkpointId 可能是字符串或数字，统一转字符串比较
    const checkedIds = new Set(checkinRecords.map(c => String(c.checkpointId)))

    const checkpointsWithStatus = checkpoints.map(cp => ({
      ...cp,
      completed: checkedIds.has(String(cp.id)) || checkedIds.has(cp.id),
    }))

    const completedCount = checkpointsWithStatus.filter(cp => cp.completed).length
    const progressPercent = checkpoints.length > 0
      ? Math.round(completedCount / checkpoints.length * 100) : 0
    const canCheckIn = checkpointsWithStatus.some(cp => !cp.completed)

    const markers = checkpointsWithStatus.map((cp) => ({
      id: cp.id,                              // markerId 必须和 checkpoints 里的 id 一致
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

    const todayStep = stepResult.code === 0 ? stepResult.data.todayStep : wx.getStorageSync('todayStep') || 0
    const todayKm = cloud.stepToKm(todayStep)

    // 找下一个未完成的打卡点，地图自动定位过去
    const nearest = checkpointsWithStatus.find(cp => !cp.completed)
    if (nearest) this.setData({ latitude: nearest.latitude, longitude: nearest.longitude, scale: 13 })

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
  },

  // 点击地图上的 marker 或底部的打卡点列表项，都走这里
  onMarkerTap(e) {
    const markerId = e.detail.markerId
    const idx = e.currentTarget?.dataset?.index    // 列表项传来的 index
    // 优先用 index（列表项点击），其次用 markerId（地图 marker 点击）
    const cp = idx !== undefined
      ? this.data.checkpoints[idx]
      : this.data.checkpoints.find(c => String(c.id) === String(markerId))

    if (!cp) {
      wx.showToast({ title: '打卡点数据异常', icon: 'none' }); return
    }

    if (cp.completed) {
      wx.showModal({
        title: cp.name,
        content: `目标：${cp.targetKm}km\n状态：已打卡 ✓`,
        showCancel: false,
        confirmText: '知道了'
      })
    } else {
      this.confirmCheckIn(cp)
    }
  },

  async confirmCheckIn(cp) {
    const { userLatitude, userLongitude, todayKm } = this.data
    if (!userLatitude || !userLongitude) {
      wx.showToast({ title: '无法获取位置，请开启位置权限', icon: 'none' }); return
    }
    const confirmed = await wx.showModal({
      title: '🎯 确认打卡',
      content: `打卡点：${cp.name}\n当前位置：${userLatitude.toFixed(4)}, ${userLongitude.toFixed(4)}\n当前里程：${todayKm}km`,
      confirmText: '确认打卡',
    }).then(r => r.confirm)
    if (confirmed) await this.performCheckIn(cp)
  },

  // 底部"立即打卡"按钮：自动找下一个未完成的打卡
  async doCheckIn() {
    const nextCp = this.data.checkpoints.find(cp => !cp.completed)
    if (!nextCp) {
      wx.showToast({ title: '已全部完成！', icon: 'none' }); return
    }
    await this.confirmCheckIn(nextCp)
  },

  async performCheckIn(cp) {
    wx.showLoading({ title: '打卡中...', mask: true })
    try {
      const result = await cloud.doCheckin({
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
        this.loadData()
      } else if (result.code === -2) {
        wx.showToast({ title: 'checkin 云函数未部署', icon: 'none', duration: 3000 })
      } else {
        wx.showToast({ title: result.message || '打卡失败', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '网络错误，请重试', icon: 'none' })
    }
  },

  viewCheckInHistory() {
    if (this.data.checkinList.length === 0) {
      wx.showToast({ title: '暂无打卡记录', icon: 'none' }); return
    }
    const records = this.data.checkinList.map(c =>
      `✅ ${c.checkpointName || c.checkpoint_name} - ${new Date(c.checkedAt || c.checked_at).toLocaleString('zh-CN')}`
    ).join('\n')
    wx.showModal({ title: '📍 打卡记录', content: records, showCancel: false, confirmText: '知道了' })
  },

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
