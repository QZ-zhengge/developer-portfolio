/**
 * 排行榜页面 - 真实API驱动
 * 支持: 今日/昨日/本周/本月/总榜/分组总榜 + 搜索 + 导出
 */
const api = require('../../utils/api.js')
const app = getApp()

Page({
  data: {
    // 登录状态
    isLoggedIn: false,
    loading: true,
    offline: false,

    // 当前标签
    currentTab: 'today',
    tabList: [
      { key: 'today', label: '今日' },
      { key: 'yesterday', label: '昨日' },
      { key: 'week', label: '本周' },
      { key: 'month', label: '本月' },
      { key: 'total', label: '总榜' },
      { key: 'groupTotal', label: '分组' },
    ],

    // 活动选择
    activityList: [],
    selectedActivityId: '',
    selectedActivityTitle: '选择活动',
    showActivityPicker: false,

    // 列表数据
    rankList: [],
    topThree: [],       // 前三名
    groups: [],          // 分组列表
    selectedGroup: 'all',
    showGroupFilter: false,

    // 搜索
    searchKey: '',
    searchLoading: false,

    // 分页
    page: 1,
    pageSize: 50,
    hasMore: false,

    // 导出
    exportLoading: false,

    // 用户今日步数（真实）
    myTodayStep: 0,
    myTodayRank: '-',
  },

  onLoad(options) {
    // 从URL参数获取活动ID（分享链接）
    if (options.activityId) {
      this.setData({ selectedActivityId: parseInt(options.activityId) })
    }
    this.checkLoginAndInit()
  },

  onShow() {
    if (this.data.isLoggedIn) {
      this.loadActivityList()
    }
  },

  onPullDownRefresh() {
    this.loadActivityList()
    this.loadRankData()
    wx.stopPullDownRefresh()
  },

  // ============ 登录检查 ============
  async checkLoginAndInit() {
    const isLoggedIn = app.checkLoginStatus()
    this.setData({ isLoggedIn })
    if (!isLoggedIn) {
      const result = await app.silentLogin()
      this.setData({ isLoggedIn: result.code === 0 })
    }
    if (this.data.isLoggedIn) {
      await this.loadActivityList()
    } else {
      this.setData({ loading: false })
    }
  },

  // ============ 活动列表 ============
  async loadActivityList() {
    const result = await api.get('/api/activities')
    if (result.offline) {
      this.setData({ offline: true, loading: false })
      return
    }
    if (result.code === 0 && result.data.length > 0) {
      let selectedId = this.data.selectedActivityId
      let selectedTitle = this.data.selectedActivityTitle

      if (!selectedId) {
        selectedId = result.data[0].id
        selectedTitle = result.data[0].title
      } else {
        const found = result.data.find(a => a.id === selectedId)
        if (found) selectedTitle = found.title
      }

      const act = result.data.find(a => a.id === selectedId) || result.data[0]
      this.setData({
        activityList: result.data,
        selectedActivityId: selectedId,
        selectedActivityTitle: selectedTitle,
        showGroupFilter: act.allow_group === 1 || act.allowGroup === true,
        groups: act.groups || [],
      })

      await this.loadRankData()
    } else {
      this.setData({ activityList: [], loading: false })
    }
  },

  // ============ 加载排行榜数据 ============
  async loadRankData() {
    if (!this.data.selectedActivityId) {
      this.setData({ rankList: [], loading: false })
      return
    }

    this.setData({ searchLoading: true })
    try {
      const params = { tab: this.data.currentTab }
      if (this.data.selectedGroup !== 'all') {
        params.group = this.data.selectedGroup
      }

      const result = await api.get(`/api/activities/${this.data.selectedActivityId}/rank`, params)

      if (result.offline) {
        this.setData({ offline: true, loading: false, searchLoading: false })
        return
      }

      if (result.code === 0) {
        let list = result.data || []

        // 搜索过滤（前端搜索）
        if (this.data.searchKey) {
          list = list.filter(item => item.name.includes(this.data.searchKey))
        }

        const topThree = list.slice(0, 3)

        // 找出自己的排名
        let myRank = '-'
        const myOpenid = app.globalData.userInfo?.openid || ''
        const idx = list.findIndex(item => item._openid === myOpenid || item.name === app.globalData.userInfo?.nickname)
        if (idx > -1) myRank = idx + 1

        this.setData({
          rankList: list,
          topThree,
          myTodayRank: myRank,
          loading: false,
          searchLoading: false,
          offline: false,
        })
      } else {
        this.setData({ loading: false, searchLoading: false })
      }
    } catch (err) {
      console.error('加载排行榜失败:', err)
      this.setData({ loading: false, searchLoading: false })
    }
  },

  // ============ 标签切换 ============
  switchTab(e) {
    const tab = e.currentTarget.dataset.tab
    this.setData({ currentTab: tab, page: 1, searchKey: '' })
    this.loadRankData()
  },

  // ============ 活动选择器 ============
  showActivityPicker() {
    const names = this.data.activityList.map(a => a.title)
    if (names.length === 0) {
      wx.showToast({ title: '暂无活动', icon: 'none' })
      return
    }
    wx.showActionSheet({
      itemList: names,
      success: (res) => {
        const act = this.data.activityList[res.tapIndex]
        this.setData({
          selectedActivityId: act.id,
          selectedActivityTitle: act.title,
          showGroupFilter: act.allow_group === 1,
          groups: act.groups || [],
          selectedGroup: 'all',
        })
        this.loadRankData()
      }
    })
  },

  // ============ 搜索 ============
  onSearchInput(e) {
    this.setData({ searchKey: e.detail.value })
  },
  onSearchConfirm() {
    this.loadRankData()
  },
  clearSearch() {
    this.setData({ searchKey: '' })
    this.loadRankData()
  },

  // ============ 分组选择 ============
  selectGroup(e) {
    const group = e.currentTarget.dataset.group
    this.setData({ selectedGroup: group })
    this.loadRankData()
  },

  // ============ 导出数据 ============
  async exportData() {
    if (this.data.rankList.length === 0) {
      wx.showToast({ title: '暂无数据可导出', icon: 'none' })
      return
    }

    wx.showModal({
      title: '📥 导出数据',
      content: `确定导出「${this.data.selectedActivityTitle}」排行榜数据吗？`,
      confirmText: '确认导出',
      success: async (res) => {
        if (!res.confirm) return
        this.setData({ exportLoading: true })

        try {
          // 调用后端导出接口获取CSV
          const result = await api.get(`/api/activities/${this.data.selectedActivityId}/export`)

          if (result.data || result.csv) {
            // 直接下载CSV
            const csv = result.data || result.csv
            await api.exportCSV(csv, `rank_${this.data.selectedActivityTitle}`)
          } else {
            // 前端生成CSV
            const list = this.data.rankList
            const isGroupTotal = this.data.currentTab === 'groupTotal'
            let csv = `排行榜 - ${this.data.selectedActivityTitle}\n`
            csv += `榜单类型,${this.data.tabList.find(t => t.key === this.data.currentTab)?.label}\n`
            csv += `导出时间,${api.formatDateTime(new Date())}\n\n`

            if (isGroupTotal) {
              csv += `排名,分组,累计步数,累计公里,成员数\n`
              list.forEach((item, i) => {
                csv += `${i+1},${item.name},${item.totalStep},${item.totalKm},${item.memberCount}\n`
              })
            } else {
              csv += `排名,姓名,分组,步数,公里\n`
              list.forEach((item, i) => {
                csv += `${i+1},"${item.name}","${item.group || ''}",${item.step},${item.km}\n`
              })
            }

            await api.exportCSV(csv, `rank_${this.data.selectedActivityTitle}`)
          }

          this.setData({ exportLoading: false })
        } catch (err) {
          console.error('导出失败:', err)
          this.setData({ exportLoading: false })
          wx.showToast({ title: '导出失败', icon: 'none' })
        }
      }
    })
  },

  // ============ 分享 ============
  onShareAppMessage() {
    return {
      title: `${this.data.selectedActivityTitle} - 步数排行榜`,
      path: `/pages/leaderboard/index?activityId=${this.data.selectedActivityId}`
    }
  },

  onShareTimeline() {
    return {
      title: `${this.data.selectedActivityTitle} - 步数排行榜`,
    }
  },
})
