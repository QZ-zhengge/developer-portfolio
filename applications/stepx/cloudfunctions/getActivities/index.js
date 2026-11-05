/**
 * 云函数：getActivities
 * 获取活动列表
 * type: 'my' | 'all' | 'joined'
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()
const _ = db.command

function getActivityStatus(act) {
  const now = new Date()
  const start = new Date(act.startDate)
  const end = new Date(act.endDate)
  if (now < start) return 'waiting'
  if (now > end) return 'ended'
  return 'active'
}

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { type } = event

  try {
    let list = []

    if (type === 'my') {
      // 我创建的活动
      const res = await db.collection('activities')
        .where({ _openid: openid })
        .orderBy('createdAt', 'desc')
        .limit(50)
        .get()
      list = res.data.map(item => ({ ...item, status: getActivityStatus(item) }))
    } else if (type === 'joined') {
      // 我参加的活动
      const memberRes = await db.collection('members')
        .where({ _openid: openid })
        .limit(50)
        .get()
      const activityIds = memberRes.data.map(m => m.activityId)
      if (activityIds.length > 0) {
        const actRes = await db.collection('activities')
          .where({ _id: _.in(activityIds) })
          .orderBy('createdAt', 'desc')
          .limit(50)
          .get()
        list = actRes.data
      }
    } else {
      // 所有活动
      const res = await db.collection('activities')
        .orderBy('createdAt', 'desc')
        .limit(50)
        .get()
      list = res.data
    }

    return { code: 0, data: list }
  } catch (err) {
    console.error('getActivities云函数错误:', err)
    return { code: -1, message: '获取失败', error: err.message }
  }
}
