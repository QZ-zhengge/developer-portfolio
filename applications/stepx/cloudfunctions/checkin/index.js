/**
 * 云函数：checkin
 * 地图打卡
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID
  const { activityId, checkpointId, checkpointName, latitude, longitude, totalKm } = event

  if (!activityId || !checkpointId) {
    return { code: -1, message: '缺少参数' }
  }

  try {
    // 检查是否已打卡
    const { data: existing } = await db.collection('checkins')
      .where({ _openid: openid, activityId, checkpointId })
      .get()
    if (existing.length > 0) {
      return { code: -1, message: '该打卡点已打卡' }
    }

    // 创建打卡记录
    await db.collection('checkins').add({
      data: {
        _openid: openid,
        activityId,
        checkpointId: String(checkpointId),
        checkpointName,
        latitude,
        longitude,
        totalKm: totalKm || '0.00',
        checkedAt: db.serverDate(),
      }
    })

    return { code: 0, message: '打卡成功' }
  } catch (err) {
    console.error('checkin云函数错误:', err)
    return { code: -1, message: '打卡失败', error: err.message }
  }
}
