/**
 * 云函数：getLeaderboard
 * 获取排行榜数据
 * tab: today/yesterday/week/month/total/groupTotal
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()
const _ = db.command

function formatDate(d) {
  return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`
}

async function getGroupRank(activityId, members, dateStart, dateEnd) {
  const openids = members.map(m => m._openid)

  const { data: stepRecords } = await db.collection('step_records')
    .where({
      _openid: _.in(openids),
      date: _.gte(dateStart).and(_.lte(dateEnd))
    })
    .limit(500)
    .get()

  // 按用户汇总
  const userSteps = {}
  for (const r of stepRecords) {
    if (!userSteps[r._openid]) userSteps[r._openid] = 0
    userSteps[r._openid] += r.step
  }

  // 按分组汇总
  const groupMap = {}
  for (const m of members) {
    const g = m.group || '未分组'
    if (!groupMap[g]) groupMap[g] = { totalStep: 0, memberCount: 0 }
    groupMap[g].totalStep += userSteps[m._openid] || 0
    groupMap[g].memberCount += 1
  }

  const list = Object.entries(groupMap).map(([name, data]) => ({
    name,
    totalStep: data.totalStep,
    totalKm: (data.totalStep * 0.7 / 1000).toFixed(2),
    memberCount: data.memberCount,
  }))
  list.sort((a, b) => b.totalStep - a.totalStep)

  return { code: 0, data: list }
}

exports.main = async (event, context) => {
  const { activityId, tab = 'today', group } = event

  if (!activityId) return { code: -1, message: '缺少活动ID' }

  try {
    // 获取活动所有成员
    const { data: members } = await db.collection('members')
      .where({ activityId })
      .limit(200)
      .get()

    if (members.length === 0) {
      return { code: 0, data: [] }
    }

    // 构建日期范围
    const now = new Date()
    let dateStart, dateEnd

    switch (tab) {
      case 'yesterday':
        const y = new Date(now)
        y.setDate(y.getDate() - 1)
        dateStart = dateEnd = formatDate(y)
        break
      case 'week':
        const weekStart = new Date(now)
        weekStart.setDate(weekStart.getDate() - weekStart.getDay())
        dateStart = formatDate(weekStart)
        dateEnd = formatDate(now)
        break
      case 'month':
        dateStart = formatDate(new Date(now.getFullYear(), now.getMonth(), 1))
        dateEnd = formatDate(now)
        break
      case 'total':
        dateStart = '2000-01-01'
        dateEnd = '2099-12-31'
        break
      default: // today
        dateStart = dateEnd = formatDate(now)
    }

    // 分组总榜
    if (tab === 'groupTotal') {
      return await getGroupRank(activityId, members, dateStart, dateEnd)
    }

    // 获取步数记录
    const openids = members.map(m => m._openid)
    const stepsFilter = {
      _openid: _.in(openids),
      date: _.gte(dateStart).and(_.lte(dateEnd))
    }
    const { data: stepRecords } = await db.collection('step_records')
      .where(stepsFilter)
      .limit(500)
      .get()

    // 汇总每个人的步数
    const stepMap = {}
    for (const r of stepRecords) {
      if (!stepMap[r._openid]) stepMap[r._openid] = 0
      stepMap[r._openid] += r.step
    }

    // 组装排行榜
    let list = members.map(m => ({
      _openid: m._openid,
      name: m.name || m.nickName || '未设置',
      group: m.group || '',
      step: stepMap[m._openid] || 0,
      km: ((stepMap[m._openid] || 0) * 0.7 / 1000).toFixed(2),
    }))

    // 分组筛选
    if (group && group !== 'all') {
      list = list.filter(item => item.group === group)
    }

    // 排序
    list.sort((a, b) => b.step - a.step)

    return { code: 0, data: list }
  } catch (err) {
    console.error('getLeaderboard云函数错误:', err)
    return { code: -1, message: '获取排行榜失败', error: err.message }
  }
}
