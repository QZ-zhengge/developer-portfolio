/**
 * 云函数：login
 * 用户登录/注册，自动创建用户记录
 */
const cloud = require('wx-server-sdk')
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV })
const db = cloud.database()

exports.main = async (event, context) => {
  const openid = context.OPENID

  try {
    // 查找是否已有用户
    const { data } = await db.collection('users').where({ _openid: openid }).get()

    if (data.length > 0) {
      // 已存在，更新登录时间
      await db.collection('users').doc(data[0]._id).update({
        data: { lastLoginAt: db.serverDate(), updatedAt: db.serverDate() }
      })
      return { code: 0, data: data[0], message: '登录成功' }
    }

    // 新用户，创建记录
    const now = new Date()
    const userResult = await db.collection('users').add({
      data: {
        _openid: openid,
        nickName: '',
        avatarUrl: '',
        totalStep: 0,
        activityCount: 0,
        checkinCount: 0,
        createdAt: now,
        updatedAt: now,
        lastLoginAt: now,
      }
    })

    const newUser = { _id: userResult._id, _openid: openid, nickName: '', totalStep: 0 }
    return { code: 0, data: newUser, message: '注册成功' }
  } catch (err) {
    console.error('login云函数错误:', err)
    return { code: -1, message: '登录失败', error: err.message }
  }
}
