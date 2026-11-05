/**
 * 创建活动页 - 真实API驱动
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    activityType: 'normal',
    // 表单数据
    title: '',
    description: '',
    startDate: '',
    endDate: '',
    regStartDate: '',
    regEndDate: '',
    // 分组
    allowGroup: false,
    groups: [],
    newGroupName: '',
    // 必填项
    requireName: false,
    requirePhone: false,
    requireEmail: false,
    requireEmpNo: false,
    requireNote: false,
    // 地图打卡
    checkpoints: [],
    mapLatitude: 31.2304,
    mapLongitude: 121.4737,
    mapScale: 13,
    tempMarker: null,
    // 状态
    submitting: false,
  },

  onLoad(options) {
    const type = options.type || 'normal'
    const now = new Date()
    const endDate = new Date(now.getTime() + 30 * 24 * 60 * 60 * 1000)
    this.setData({
      activityType: type,
      startDate: app.formatDate(now),
      endDate: app.formatDate(endDate),
      regStartDate: app.formatDate(now),
      regEndDate: app.formatDate(endDate),
    })
    // 获取当前位置
    this.getCurrentLocation()
  },

  getCurrentLocation() {
    wx.getLocation({
      type: 'gcj02',
      success: (res) => {
        this.setData({
          mapLatitude: res.latitude,
          mapLongitude: res.longitude,
        })
      }
    })
  },

  // 输入处理
  onTitleInput(e) { this.setData({ title: e.detail.value }) },
  onDescInput(e) { this.setData({ description: e.detail.value }) },
  onRegStartChange(e) { this.setData({ regStartDate: e.detail.value }) },
  onRegEndChange(e) { this.setData({ regEndDate: e.detail.value }) },
  onStartChange(e) { this.setData({ startDate: e.detail.value }) },
  onEndChange(e) { this.setData({ endDate: e.detail.value }) },

  // 开关
  onAllowGroupChange(e) { this.setData({ allowGroup: e.detail.value }) },
  onRequireNameChange(e) { this.setData({ requireName: e.detail.value }) },
  onRequirePhoneChange(e) { this.setData({ requirePhone: e.detail.value }) },
  onRequireEmailChange(e) { this.setData({ requireEmail: e.detail.value }) },
  onRequireEmpNoChange(e) { this.setData({ requireEmpNo: e.detail.value }) },
  onRequireNoteChange(e) { this.setData({ requireNote: e.detail.value }) },

  // 分组管理
  onGroupNameInput(e) { this.setData({ newGroupName: e.detail.value }) },
  addGroup() {
    const name = this.data.newGroupName.trim()
    if (!name) { wx.showToast({ title: '请输入分组名称', icon: 'none' }); return }
    if (this.data.groups.includes(name)) { wx.showToast({ title: '分组已存在', icon: 'none' }); return }
    this.setData({ groups: [...this.data.groups, name], newGroupName: '' })
  },
  removeGroup(e) {
    const groups = [...this.data.groups]
    groups.splice(e.currentTarget.dataset.index, 1)
    this.setData({ groups })
  },

  // 地图点击添加打卡点
  onMapTap(e) {
    if (this.data.activityType !== 'map') return
    const { latitude, longitude } = e.detail
    this.setData({ tempMarker: { latitude, longitude } })
    this.showAddCheckpointDialog()
  },

  showAddCheckpointDialog() {
    wx.showModal({
      title: '📍 添加打卡点',
      content: '输入打卡点名称',
      editable: true,
      placeholderText: '例如：5公里处',
      success: (res) => {
        if (res.confirm && res.content?.trim()) {
          this.promptForKm(res.content.trim())
        }
      }
    })
  },

  promptForKm(name) {
    wx.showModal({
      title: `🎯 「${name}」目标公里`,
      content: '输入目标距离（公里）',
      editable: true,
      placeholderText: '5',
      success: (res) => {
        let km = res.confirm && res.content ? parseFloat(res.content) : 0
        if (isNaN(km) || km < 0) km = 0

        const checkpoints = [...this.data.checkpoints, {
          id: Date.now(),
          name,
          latitude: this.data.tempMarker.latitude,
          longitude: this.data.tempMarker.longitude,
          targetKm: km,
          completed: false,
        }]
        this.setData({ checkpoints, tempMarker: null })
        wx.showToast({ title: `已添加「${name}」`, icon: 'success' })
      }
    })
  },

  removeCheckpoint(e) {
    const checkpoints = [...this.data.checkpoints]
    checkpoints.splice(e.currentTarget.dataset.index, 1)
    this.setData({ checkpoints })
  },

  // 提交
  async submitForm() {
    if (!this.data.title.trim()) {
      wx.showToast({ title: '请输入活动标题', icon: 'none' }); return
    }
    if (!this.data.startDate || !this.data.endDate) {
      wx.showToast({ title: '请选择活动日期', icon: 'none' }); return
    }

    this.setData({ submitting: true })
    wx.showLoading({ title: '创建中...', mask: true })

    try {
      const result = await api.post('/api/activities', {
        title: this.data.title.trim(),
        description: this.data.description.trim(),
        type: this.data.activityType,
        startDate: this.data.startDate,
        endDate: this.data.endDate,
        regStartDate: this.data.regStartDate,
        regEndDate: this.data.regEndDate,
        allowGroup: this.data.allowGroup,
        groups: this.data.groups,
        requireName: this.data.requireName,
        requirePhone: this.data.requirePhone,
        requireEmail: this.data.requireEmail,
        requireEmpNo: this.data.requireEmpNo,
        requireNote: this.data.requireNote,
        checkpoints: this.data.checkpoints,
      })

      wx.hideLoading()

      if (result.code === 0) {
        wx.showToast({ title: '✅ 创建成功！', icon: 'success' })
        setTimeout(() => wx.navigateBack(), 1500)
      } else {
        wx.showToast({ title: result.message || '创建失败', icon: 'none' })
        this.setData({ submitting: false })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '网络错误，创建失败', icon: 'none' })
      this.setData({ submitting: false })
    }
  },
})
