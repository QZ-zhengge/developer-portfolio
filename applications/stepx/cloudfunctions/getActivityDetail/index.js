/**
 * 云函数：getActivityDetail
 * 获取活动详情（含打卡记录、加入状态）
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { activityId, includeCheckins } = event

  if (!activityId) return { code: -1, message: '缺少活动ID' }

  try {
    // 获取活动
    const { data: activities } = await db.collection('activities')
      .where({ _id: activityId })
      .limit(1)
      .get()

    if (activities.length === 0) return { code: -1, message: '活动不存在' }

    const act = activities[0]

    // 检查当前用户是否已加入
    const { data: membership } = await db.collection('members')
      .where({ _openid: openid, activityId })
      .limit(1)
      .get()

    act.isJoined = membership.length > 0
    act.isCreator = act._openid === openid

    // 获取打卡记录
    if (includeCheckins) {
      const { data: checkins } = await db.collection('checkins')
        .where({ activityId })
        .orderBy('checkedAt', 'desc')
        .limit(100)
        .get()
      act.checkins = checkins
    } else {
      // 获取当前用户的打卡记录
      const { data: myCheckins } = await db.collection('checkins')
        .where({ _openid: openid, activityId })
        .orderBy('checkedAt', 'desc')
        .limit(100)
        .get()
      act.checkins = myCheckins
    }

    return { code: 0, data: act }
  } catch (err) {
    console.error('getActivityDetail云函数错误:', err)
    return { code: -1, message: '获取失败', error: err.message }
  }
}
