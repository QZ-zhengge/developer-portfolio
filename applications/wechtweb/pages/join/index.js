/**
 * 加入活动页 - 真实API驱动
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    activityId: '',
    activity: null,
    loading: true,
    // 表单
    formData: {
      name: '',
      phone: '',
      email: '',
      empNo: '',
      note: '',
      group: '',
    },
  },

  onLoad(options) {
    const id = options.activityId
    if (!id) {
      wx.showToast({ title: '无效的活动链接', icon: 'none' })
      setTimeout(() => wx.navigateBack(), 1500)
      return
    }
    this.setData({ activityId: parseInt(id) })
    this.loadActivity()
    // 自动填入昵称
    const userInfo = app.globalData.userInfo
    if (userInfo?.nickname) {
      this.setData({'formData.name': userInfo.nickname})
    }
  },

  async loadActivity() {
    try {
      const result = await api.get(`/api/activities/${this.data.activityId}`)
      if (result.code === 0) {
        // 检查报名时间
        const now = new Date()
        const regStart = new Date(result.data.reg_start_date || result.data.regStartDate)
        const regEnd = new Date(result.data.reg_end_date || result.data.regEndDate)
        if (now < regStart) {
          wx.showToast({ title: '报名未开始', icon: 'none' })
        } else if (now > regEnd) {
          wx.showToast({ title: '报名已截止', icon: 'none' })
        }
        this.setData({ activity: result.data, loading: false })
      } else {
        wx.showToast({ title: '活动不存在', icon: 'none' })
        setTimeout(() => wx.navigateBack(), 1500)
      }
    } catch (err) {
      wx.showToast({ title: '加载失败', icon: 'none' })
      this.setData({ loading: false })
    }
  },

  // 输入
  onNameInput(e) { this.setData({'formData.name': e.detail.value}) },
  onPhoneInput(e) { this.setData({'formData.phone': e.detail.value}) },
  onEmailInput(e) { this.setData({'formData.email': e.detail.value}) },
  onEmpNoInput(e) { this.setData({'formData.empNo': e.detail.value}) },
  onNoteInput(e) { this.setData({'formData.note': e.detail.value}) },
  selectGroup(e) {
    this.setData({'formData.group': e.currentTarget.dataset.group})
  },

  // 验证
  validate() {
    const { formData, activity } = this.data
    if (!formData.name.trim() && (activity.require_name || activity.requireName)) {
      return '请输入姓名'
    }
    if (activity.require_phone || activity.requirePhone) {
      if (!formData.phone.trim()) return '请输入手机号'
      if (!/^1[3-9]\d{9}$/.test(formData.phone)) return '手机号格式不正确'
    }
    if (activity.require_email || activity.requireEmail) {
      if (!formData.email.trim()) return '请输入邮箱'
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email)) return '邮箱格式不正确'
    }
    if (activity.require_emp_no || activity.requireEmpNo) {
      if (!formData.empNo.trim()) return '请输入工号'
    }
    if (activity.require_note || activity.requireNote) {
      if (!formData.note.trim()) return '请输入备注'
    }
    if (activity.allow_group || activity.allowGroup) {
      const groups = activity.groups || []
      if (groups.length > 0 && !formData.group) {
        return '请选择分组'
      }
    }
    return null
  },

  // 提交
  async submitForm() {
    // 确保登录
    if (!app.globalData.isLoggedIn) {
      const result = await app.silentLogin()
      if (result.code !== 0) {
        wx.showToast({ title: '请先登录', icon: 'none' }); return
      }
    }

    const error = this.validate()
    if (error) { wx.showToast({ title: error, icon: 'none' }); return }

    wx.showLoading({ title: '加入中...', mask: true })
    try {
      const result = await api.post(`/api/activities/${this.data.activityId}/join`, {
        name: this.data.formData.name.trim(),
        phone: this.data.formData.phone.trim(),
        email: this.data.formData.email.trim(),
        empNo: this.data.formData.empNo.trim(),
        note: this.data.formData.note.trim(),
        group: this.data.formData.group || '',
      })
      wx.hideLoading()

      if (result.code === 0) {
        wx.showToast({ title: '🎉 加入成功！', icon: 'success' })
        setTimeout(() => {
          wx.redirectTo({ url: `/pages/activity/index?id=${this.data.activityId}` })
        }, 1500)
      } else {
        wx.showToast({ title: result.message || '加入失败', icon: 'none' })
      }
    } catch (err) {
      wx.hideLoading()
      wx.showToast({ title: '网络错误', icon: 'none' })
    }
  },
})
