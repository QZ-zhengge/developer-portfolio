/**
 * 排行榜页面 - 微信云开发版
 */
const cloud = require('../../utils/cloud.js')
const app = getApp()

Page({
  data: {
    isLoggedIn: false,
    loading: true,
    currentTab: 'today',
    tabList: [
      { key: 'today', label: '今日' },
      { key: 'yesterday', label: '昨日' },
      { key: 'week', label: '本周' },
      { key: 'month', label: '本月' },
      { key: 'total', label: '总榜' },
      { key: 'groupTotal', label: '分组' },
    ],
    activityList: [],
    selectedActivityId: '',
    selectedActivityTitle: '选择活动',
    showActivityPicker: false,
    rankList: [],
    topThree: [],
    groups: [],
    selectedGroup: 'all',
    showGroupFilter: false,
    searchKey: '',
    searchLoading: false,
    page: 1,
    pageSize: 50,
    hasMore: false,
    exportLoading: false,
    myTodayStep: 0,
    myTodayRank: '-',
  },

  onLoad(options) {
    if (options.activityId) this.setData({ selectedActivityId: options.activityId })
    this.checkLoginAndInit()
  },

  onShow() {
    if (this.data.isLoggedIn) this.loadActivityList()
  },

  onPullDownRefresh() {
    this.loadActivityList()
    this.loadRankData()
    wx.stopPullDownRefresh()
  },

  async checkLoginAndInit() {
    const isLoggedIn = app.checkLoginStatus()
    this.setData({ isLoggedIn })
    if (!isLoggedIn) {
      wx.showLoading({ title: '登录中...', mask: true })
      const result = await app.ensureLogin()
      wx.hideLoading()
      if (result.code === -2) {
        wx.showModal({
          title: '⚠️ 云函数未部署',
          content: '排行榜功能所需的云函数尚未部署。\n\n请在开发者工具左侧「cloudfunctions」文件夹，右键 → 「上传并部署：云端安装依赖」（每个云函数都要操作），然后重新编译。',
          showCancel: false,
          confirmText: '知道了'
        })
        this.setData({ isLoggedIn: false, loading: false })
        return
      }
      if (result.code !== 0) {
        wx.showToast({ title: '登录失败，请检查网络后重试', icon: 'none', duration: 2500 })
        this.setData({ isLoggedIn: false, loading: false })
        return
      }
      this.setData({ isLoggedIn: true })
    }
    if (this.data.isLoggedIn) await this.loadActivityList()
    else this.setData({ loading: false })
  },

  async loadActivityList() {
    const result = await cloud.getActivities('all')
    if (result.code === -2) {
      wx.showToast({ title: '请先部署 getActivities 云函数', icon: 'none', duration: 3000 })
      this.setData({ loading: false }); return
    }
    if (result.code === -1) {
      wx.showToast({ title: '加载失败，稍后重试', icon: 'none' })
      this.setData({ loading: false }); return
    }
    if (result.code === 0 && result.data?.length > 0) {
      let selectedId = this.data.selectedActivityId
      let selectedTitle = this.data.selectedActivityTitle
      if (!selectedId) {
        selectedId = result.data[0]._id
        selectedTitle = result.data[0].title
      } else {
        const found = result.data.find(a => a._id === selectedId)
        if (found) selectedTitle = found.title
      }
      const act = result.data.find(a => a._id === selectedId) || result.data[0]
      this.setData({
        activityList: result.data,
        selectedActivityId: selectedId,
        selectedActivityTitle: selectedTitle,
        showGroupFilter: act.allowGroup === true,
        groups: act.groups || [],
      })
      await this.loadRankData()
    } else {
      this.setData({ activityList: [], loading: false })
    }
  },

  async loadRankData() {
    if (!this.data.selectedActivityId) {
      this.setData({ rankList: [], loading: false }); return
    }
    this.setData({ searchLoading: true })
    try {
      const params = {
        activityId: this.data.selectedActivityId,
        tab: this.data.currentTab,
      }
      if (this.data.selectedGroup !== 'all') params.group = this.data.selectedGroup

      const result = await cloud.getLeaderboard(params)

      if (result.code === 0) {
        let list = result.data || []
        if (this.data.searchKey) {
          list = list.filter(item => item.name.includes(this.data.searchKey))
        }
        // 添加排名
        list = list.map((item, i) => ({ ...item, rank: i + 1 }))
        const topThree = list.slice(0, 3)

        // 找自己的排名
        let myRank = '-'
        const myOpenid = app.globalData.userInfo?._openid || ''
        const idx = list.findIndex(item => item._openid === myOpenid)
        if (idx > -1) myRank = idx + 1

        this.setData({ rankList: list, topThree, myTodayRank: myRank, loading: false, searchLoading: false })
      } else if (result.code === -2) {
        wx.showToast({ title: 'getLeaderboard 云函数未部署', icon: 'none', duration: 3000 })
        this.setData({ loading: false, searchLoading: false })
      } else {
        wx.showToast({ title: '加载排行榜失败', icon: 'none' })
        this.setData({ loading: false, searchLoading: false })
      }
    } catch (err) {
      console.error('加载排行榜失败:', err)
      this.setData({ loading: false, searchLoading: false })
    }
  },

  switchTab(e) {
    this.setData({ currentTab: e.currentTarget.dataset.tab, page: 1, searchKey: '' })
    this.loadRankData()
  },

  showActivityPicker() {
    const names = this.data.activityList.map(a => a.title)
    if (names.length === 0) { wx.showToast({ title: '暂无活动', icon: 'none' }); return }
    wx.showActionSheet({
      itemList: names,
      success: (res) => {
        const act = this.data.activityList[res.tapIndex]
        this.setData({
          selectedActivityId: act._id,
          selectedActivityTitle: act.title,
          showGroupFilter: act.allowGroup === true,
          groups: act.groups || [],
          selectedGroup: 'all',
        })
        this.loadRankData()
      }
    })
  },

  onSearchInput(e) { this.setData({ searchKey: e.detail.value }) },
  onSearchConfirm() { this.loadRankData() },
  clearSearch() { this.setData({ searchKey: '' }); this.loadRankData() },

  selectGroup(e) {
    this.setData({ selectedGroup: e.currentTarget.dataset.group })
    this.loadRankData()
  },

  async exportData() {
    if (this.data.rankList.length === 0) {
      wx.showToast({ title: '暂无数据可导出', icon: 'none' }); return
    }
    const confirmed = await wx.showModal({
      title: '📥 导出数据',
      content: `确定导出「${this.data.selectedActivityTitle}」排行榜数据吗？`,
      confirmText: '确认导出',
    }).then(r => r.confirm)
    if (!confirmed) return

    this.setData({ exportLoading: true })
    try {
      const list = this.data.rankList
      const isGroupTotal = this.data.currentTab === 'groupTotal'
      let csv = `排行榜 - ${this.data.selectedActivityTitle}\n`
      csv += `榜单类型,${this.data.tabList.find(t => t.key === this.data.currentTab)?.label}\n`
      csv += `导出时间,${cloud.formatDateTime(new Date())}\n\n`
      if (isGroupTotal) {
        csv += `排名,分组,累计步数,累计公里,成员数\n`
        list.forEach((item) => { csv += `${item.rank},${item.name},${item.totalStep},${item.totalKm},${item.memberCount}\n` })
      } else {
        csv += `排名,姓名,分组,步数,公里\n`
        list.forEach((item) => { csv += `${item.rank},"${item.name}","${item.group || ''}",${item.step},${item.km}\n` })
      }
      await cloud.exportCSV(csv, `rank_${this.data.selectedActivityTitle}`)
      this.setData({ exportLoading: false })
    } catch (err) {
      this.setData({ exportLoading: false })
      wx.showToast({ title: '导出失败', icon: 'none' })
    }
  },

  onShareAppMessage() {
    return {
      title: `${this.data.selectedActivityTitle} - 步数排行榜`,
      path: `/pages/leaderboard/index?activityId=${this.data.selectedActivityId}`
    }
  },
  onShareTimeline() {
    return { title: `${this.data.selectedActivityTitle} - 步数排行榜` }
  },
})
