/**
 * 云函数：deleteActivity
 * 删除活动（仅创建者可操作）
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { activityId } = event

  if (!activityId) return { code: -1, message: '缺少活动ID' }

  try {
    // 验证权限
    const { data: activities } = await db.collection('activities')
      .where({ _id: activityId })
      .limit(1)
      .get()

    if (activities.length === 0) return { code: -1, message: '活动不存在' }
    if (activities[0]._openid !== openid) return { code: -1, message: '无权删除' }

    // 删除活动
    await db.collection('activities').doc(activityId).remove()

    // 删除相关成员
    const { data: members } = await db.collection('members')
      .where({ activityId })
      .limit(200)
      .get()
    for (const m of members) {
      await db.collection('members').doc(m._id).remove()
    }

    // 删除相关打卡记录
    const { data: checkins } = await db.collection('checkins')
      .where({ activityId })
      .limit(500)
      .get()
    for (const c of checkins) {
      await db.collection('checkins').doc(c._id).remove()
    }

    return { code: 0, message: '删除成功' }
  } catch (err) {
    console.error('deleteActivity云函数错误:', err)
    return { code: -1, message: '删除失败', error: err.message }
  }
}
