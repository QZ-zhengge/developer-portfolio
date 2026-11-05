/**
 * 加入活动页 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    activityId: '',
    activity: null,
    loading: true,
    formData: {
      name: '', phone: '', email: '', empNo: '', note: '', group: '',
    },
  },

  onLoad(options) {
    if (!options.activityId) {
      wx.showToast({ title: '无效的活动链接', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500); return
    }
    this.setData({ activityId: options.activityId })
    this.loadActivity()
    const userInfo = app.globalData.userInfo
    if (userInfo?.nickName) this.setData({ 'formData.name': userInfo.nickName })
  },

  async loadActivity() {
    const result = await cloud.getActivityDetail(this.data.activityId)
    if (result.code === 0) {
      const act = result.data
      const now = new Date()
      const regEnd = new Date(act.regEndDate)
      if (now > regEnd) wx.showToast({ title: '报名已截止', icon: 'none' })
      this.setData({ activity: act, loading: false })
    } else if (result.code === -2) {
      wx.showToast({ title: 'getActivityDetail 云函数未部署', icon: 'none', duration: 3000 })
      this.setData({ loading: false })
    } else {
      wx.showToast({ title: '活动不存在', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500)
    }
  },

  onNameInput(e) { this.setData({ 'formData.name': e.detail.value }) },
  onPhoneInput(e) { this.setData({ 'formData.phone': e.detail.value }) },
  onEmailInput(e) { this.setData({ 'formData.email': e.detail.value }) },
  onEmpNoInput(e) { this.setData({ 'formData.empNo': e.detail.value }) },
  onNoteInput(e) { this.setData({ 'formData.note': e.detail.value }) },
  selectGroup(e) { this.setData({ 'formData.group': e.currentTarget.dataset.group }) },

  validate() {
    const { formData, activity } = this.data
    if (!formData.name.trim() && activity.requireName) return '请输入姓名'
    if (activity.requirePhone) {
      if (!formData.phone.trim()) return '请输入手机号'
      if (!/^1[3-9]\d{9}$/.test(formData.phone)) return '手机号格式不正确'
    }
    if (activity.requireEmail) {
      if (!formData.email.trim()) return '请输入邮箱'
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) return '邮箱格式不正确'
    }
    if (activity.requireEmpNo && !formData.empNo.trim()) return '请输入工号'
    if (activity.requireNote && !formData.note.trim()) return '请输入备注'
    if (activity.allowGroup && activity.groups?.length > 0 && !formData.group) return '请选择分组'
    return null
  },

  async submitForm() {
    if (!app.globalData.isLoggedIn) {
      const r = await app.ensureLogin()
      if (r.code && r.code !== 0) { wx.showToast({ title: '请先登录', icon: 'none' }); return }
    }
    const error = this.validate()
    if (error) { wx.showToast({ title: error, icon: 'none' }); return }

    wx.showLoading({ title: '加入中...', mask: true })
    try {
      const result = await cloud.joinActivity({
        activityId: this.data.activityId,
        ...this.data.formData,
      })
      wx.hideLoading()
      if (result.code === 0) {
        wx.showToast({ title: '🎉 加入成功！', icon: 'success' })
        setTimeout(() => wx.redirectTo({ url: `/pages/activity/index?id=${this.data.activityId}` }), 1500)
      } else {
        wx.showToast({ title: result.message || '加入失败', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '网络错误', icon: 'none' })
    }
  },
})