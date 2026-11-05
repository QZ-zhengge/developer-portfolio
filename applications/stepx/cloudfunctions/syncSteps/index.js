/**
 * 云函数：syncSteps
 * 同步微信运动步数到云端数据库
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { steps } = event // [{ date, step }]

  if (!steps || !Array.isArray(steps)) {
    return { code: -1, message: '无步数数据' }
  }

  try {
    // 遍历写入步数记录
    for (const item of steps) {
      if (!item.step || item.step <= 0) continue
      const date = item.date || (item.timestamp
        ? new Date(item.timestamp).toISOString().split('T')[0]
        : '')
      if (!date) continue

      const { data: existing } = await db.collection('step_records')
        .where({ _openid: openid, date })
        .get()

      if (existing.length > 0) {
        await db.collection('step_records').doc(existing[0]._id).update({
          data: { step: item.step, updatedAt: db.serverDate() }
        })
      } else {
        await db.collection('step_records').add({
          data: {
            _openid: openid,
            date,
            step: item.step,
            createdAt: db.serverDate(),
            updatedAt: db.serverDate(),
          }
        })
      }
    }

    return { code: 0, data: { count: steps.length }, message: '同步成功' }
  } catch (err) {
    console.error('syncSteps云函数错误:', err)
    return { code: -1, message: '同步失败', error: err.message }
  }
}
