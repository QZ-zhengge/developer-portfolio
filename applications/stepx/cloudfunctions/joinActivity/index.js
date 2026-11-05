/**
 * 云函数：joinActivity
 * 加入活动
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { activityId, name, phone, email, empNo, note, group } = event

  if (!activityId) return { code: -1, message: '缺少活动ID' }

  try {
    // 检查活动是否存在
    const { data: activities } = await db.collection('activities').where({ _id: activityId }).get()
    if (activities.length === 0) return { code: -1, message: '活动不存在' }

    const act = activities[0]

    // 检查报名时间
    const now = new Date()
    const regEnd = new Date(act.regEndDate || act.endDate)
    if (now > regEnd) return { code: -1, message: '报名已截止' }

    // 检查是否已加入
    const { data: existing } = await db.collection('members')
      .where({ _openid: openid, activityId })
      .get()
    if (existing.length > 0) return { code: -1, message: '已加入该活动' }

    // 加入
    await db.collection('members').add({
      data: {
        _openid: openid,
        activityId,
        name: name || '',
        phone: phone || '',
        email: email || '',
        empNo: empNo || '',
        note: note || '',
        group: group || '',
        joinedAt: db.serverDate(),
      }
    })

    // 更新活动人数
    await db.collection('activities').doc(activityId).update({
      data: { memberCount: db.command.inc(1), updatedAt: db.serverDate() }
    })

    return { code: 0, message: '加入成功' }
  } catch (err) {
    console.error('joinActivity云函数错误:', err)
    return { code: -1, message: '加入失败', error: err.message }
  }
}
