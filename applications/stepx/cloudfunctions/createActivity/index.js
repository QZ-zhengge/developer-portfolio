/**
 * 云函数：createActivity
 * 创建活动
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()
const _ = db.command

exports.main = async (event, context) => {
  const openid = context.OPENID
  const {
    title, description, type, startDate, endDate,
    regStartDate, regEndDate, allowGroup, groups,
    requireName, requirePhone, requireEmail, requireEmpNo, requireNote,
    checkpoints,
  } = event

  if (!title) return { code: -1, message: '请输入活动标题' }

  try {
    const result = await db.collection('activities').add({
      data: {
        _openid: openid,
        title,
        description: description || '',
        type: type || 'normal',
        startDate,
        endDate,
        regStartDate: regStartDate || startDate,
        regEndDate: regEndDate || endDate,
        allowGroup: allowGroup || false,
        groups: groups || [],
        requireName: requireName || false,
        requirePhone: requirePhone || false,
        requireEmail: requireEmail || false,
        requireEmpNo: requireEmpNo || false,
        requireNote: requireNote || false,
        checkpoints: checkpoints || [],
        memberCount: 1,
        createdAt: db.serverDate(),
        updatedAt: db.serverDate(),
      }
    })

    // 创建者自动成为成员
    await db.collection('members').add({
      data: {
        _openid: openid,
        activityId: result._id,
        name: '',
        group: '',
        joinedAt: db.serverDate(),
      }
    })

    return { code: 0, data: { _id: result._id }, message: '创建成功' }
  } catch (err) {
    console.error('createActivity云函数错误:', err)
    return { code: -1, message: '创建失败', error: err.message }
  }
}
