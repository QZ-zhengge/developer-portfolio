"""
apps/user_app/router.py - 用户端路由定义

职责：
- 接收 HTTP 请求，调用 service 层
- 参数校验（依赖 Pydantic 模型）
- 异常转换为 HTTP 响应
- 不包含业务逻辑
"""
from __future__ import annotations

import random
import secrets
import asyncio
from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Form
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.responses import HTMLResponse

from core import (
    bearer, decode_token, create_user_token, send_verify_code,
    get_pool, get_sync_conn,
)
from core.security import get_current_user
from core.exceptions import SmsException, AppException
from apps.user_app.models import (
    SendCodeReq, LoginReq, OrderCreateReq, MatchStepReq, PaymentConfirmReq,
    TokenResp, SendCodeResp, OrderCreateResp, MatchStepResp,
    AgentQrResp, ProvinceResp, CityResp, OnlineCountResp,
    PaymentConfirmResp, AgreementResp,
    WechatPhoneLoginReq, WechatCheckResp,
    UserPreferencesReq, UserPreferencesResp,
)
from apps.user_app import service as svc

router = APIRouter(tags=["用户端"])


# ── 页面 ───────────────────────────────────────────────────────────────────────────
@router.get("/user", response_class=HTMLResponse)
async def user_page():
    """用户端页面"""
    from core import user_app_static_dir
    import os
    path = os.path.join(user_app_static_dir(), "index.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@router.get("/agreement", response_class=HTMLResponse)
async def agreement_page():
    """用户协议页面"""
    from core import static_dir
    import os
    path = os.path.join(static_dir(), "public", "agreement.html")
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


# ── 依赖 ─────────────────────────────────────────────────────────────────────────
async def get_auth_user(
    creds: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict:
    """获取当前登录用户（完整用户字典）"""
    payload = decode_token(creds.credentials)
    user_id = payload.get("sub")
    if not user_id or payload.get("role") != "user":
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    user = await svc.get_user_by_id(int(user_id))
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user


# ── API ─────────────────────────────────────────────────────────────────────────
@router.post("/api/send_code", response_model=SendCodeResp)
async def send_code(req: SendCodeReq):
    """发送短信验证码（含频率限制 + 安全随机数）"""
    if not req.phone or len(req.phone) != 11:
        raise HTTPException(status_code=400, detail="请输入正确的11位手机号")

    # 频率限制：60秒内同一手机号不可重复发送
    recent = await svc.get_latest_code_time(req.phone)
    if recent and (datetime.now() - recent).total_seconds() < 60:
        raise HTTPException(status_code=429, detail="发送过于频繁，请60秒后重试")

    # 使用密码学安全随机数生成验证码
    code = str(secrets.randbelow(900000) + 100000)

    try:
        # SMS SDK 是同步调用，放到线程池避免阻塞事件循环
        await asyncio.to_thread(send_verify_code, req.phone, code)
    except SmsException as e:
        raise HTTPException(status_code=500, detail=str(e))

    await svc.create_verify_code(req.phone, code)
    return SendCodeResp()


@router.post("/api/login", response_model=TokenResp)
async def login(req: LoginReq):
    """手机号+验证码登录"""
    if not await svc.consume_verify_code(req.phone, req.code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")

    user = await svc.get_user_by_phone(req.phone)
    is_new = not user
    if is_new:
        username = f"用户{req.phone[-4:]}"
        user_id = await svc.create_user(username, req.phone)
        user = await svc.get_user_by_id(user_id)
        await svc.record_login(user["id"], is_new=True)
    else:
        await svc.record_login(user["id"], is_new=False)

    token = create_user_token(user["id"], user["username"])
    return TokenResp(access_token=token, username=user["username"])


# ── 微信登录 ─────────────────────────────────────────────────────────────────
@router.get("/api/wechat/check", response_model=WechatCheckResp)
def wechat_check():
    """
    检测当前环境是否为微信浏览器，以及微信登录是否可用。
    前端在页面加载时调用此接口判断显示哪种登录方式。
    """
    from core.config import WECHAT_APP_ID
    # 微信浏览器UA检测由前端JS完成，此接口仅返回 AppID 配置状态
    wechat_ready = bool(WECHAT_APP_ID)
    return WechatCheckResp(in_wechat=False, wechat_ready=wechat_ready, app_id=WECHAT_APP_ID)


@router.post("/api/wechat/phone-login", response_model=TokenResp)
async def wechat_phone_login(req: WechatPhoneLoginReq):
    """
    微信手机号登录（静默授权）。
    适用于在微信内打开的网页：
      1. 前端通过微信 JS-SDK 的 wx.getPhoneNumber 获取手机号 + openid
      2. 前端将 phone / openid 提交到本接口完成登录
    """
    token, username = await svc.wechat_login(
        phone=req.phone,
        openid=req.openid,
        nickname=req.nickname,
        avatar=req.avatar,
    )
    return TokenResp(access_token=token, username=username)


from fastapi.responses import RedirectResponse

@router.get("/api/wechat/oauth/callback")
async def wechat_oauth_callback(code: str = "", return_url: str = ""):
    """
    微信 OAuth2.0 授权回调。
    微信授权后会携带 code 跳转到此接口，后端用 code 换取用户信息并完成登录。
    """
    from core.config import WECHAT_APP_ID, WECHAT_APP_SECRET

    if not code:
        # 授权失败，跳回原页面
        redirect_url = return_url or "/"
        return RedirectResponse(url=redirect_url)

    try:
        import httpx

        # 1. 用 code 换取 access_token + openid
        token_url = (
            f"https://api.weixin.qq.com/sns/oauth2/access_token?"
            f"appid={WECHAT_APP_ID}&secret={WECHAT_APP_SECRET}&code={code}&grant_type=authorization_code"
        )
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(token_url)
            token_data = resp.json()

        if "access_token" not in token_data:
            # 换取失败，跳回原页面
            redirect_url = return_url or "/"
            return RedirectResponse(url=redirect_url)

        access_token = token_data["access_token"]
        openid = token_data.get("openid", "")

        # 2. 获取用户信息
        user_info_url = (
            f"https://api.weixin.qq.com/sns/userinfo?"
            f"access_token={access_token}&openid={openid}&lang=zh_CN"
        )
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(user_info_url)
            user_info = resp.json()

        nickname = user_info.get("nickname", "")
        avatar = user_info.get("headimgurl", "")

        # 3. 调用登录逻辑（自动创建用户）
        token, username = await svc.wechat_login(
            phone=None,
            openid=openid,
            nickname=nickname,
            avatar=avatar,
        )

        # 4. 跳回原页面，带上 token
        separator = "&" if "?" in return_url else "?"
        redirect_url = f"{return_url}{separator}wechat_token={token}&wechat_username={username}"
        return RedirectResponse(url=redirect_url)

    except Exception as e:
        # 出错时跳回原页面
        redirect_url = return_url or "/"
        return RedirectResponse(url=redirect_url)


import hashlib
import time

@router.get("/api/wechat/sign")
async def wechat_js_sign(url: str = ""):
    """
    微信 JS-SDK 签名接口。
    返回 wx.config 所需的 appId, timestamp, nonceStr, signature。
    前端需传入当前页面 URL（去掉 hash 部分）。
    """
    from core.config import WECHAT_APP_ID, WECHAT_APP_SECRET

    if not WECHAT_APP_ID or not WECHAT_APP_SECRET:
        raise HTTPException(status_code=400, detail="微信AppID/AppSecret未配置")

    # 1. 获取 access_token（带缓存）
    cache_key = "_wechat_access_token"
    cached = getattr(wechat_js_sign, "_cache", {})
    now = time.time()
    access_token = None

    if cache_key in cached and cached[cache_key + "_exp"] > now:
        access_token = cached[cache_key]
    else:
        token_url = (
            f"https://api.weixin.qq.com/cgi-bin/token?"
            f"grant_type=client_credential&appid={WECHAT_APP_ID}&secret={WECHAT_APP_SECRET}"
        )
        import httpx
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(token_url)
            data = resp.json()
        if "access_token" not in data:
            raise HTTPException(status_code=500, detail=f"获取access_token失败: {data.get('errmsg', '未知错误')}")
        access_token = data["access_token"]
        # 缓存 access_token（有效期2小时，提前5分钟过期）
        wechat_js_sign._cache = wechat_js_sign._cache if hasattr(wechat_js_sign, "_cache") else {}
        wechat_js_sign._cache[cache_key] = access_token
        wechat_js_sign._cache[cache_key + "_exp"] = now + 6900  # 1小时55分钟

    # 2. 获取 jsapi_ticket（带缓存）
    ticket_key = "_wechat_jsapi_ticket"
    jsapi_ticket = None

    if ticket_key in cached and cached[ticket_key + "_exp"] > now:
        jsapi_ticket = cached[ticket_key]
    else:
        ticket_url = f"https://api.weixin.qq.com/cgi-bin/ticket/getticket?access_token={access_token}&type=jsapi"
        import httpx
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(ticket_url)
            data = resp.json()
        if "ticket" not in data:
            raise HTTPException(status_code=500, detail=f"获取jsapi_ticket失败: {data.get('errmsg', '未知错误')}")
        jsapi_ticket = data["ticket"]
        wechat_js_sign._cache[ticket_key] = jsapi_ticket
        wechat_js_sign._cache[ticket_key + "_exp"] = now + 6900

    # 3. 生成签名
    timestamp = str(int(now))
    nonce_str = secrets.token_hex(16)
    # 使用前端传入的当前页面 URL（必须与微信后台配置的域名匹配）
    # 去掉 hash 部分，只保留 protocol + host + path + query
    sign_url = url or "https://dongrong.xyz/user"

    sign_str = f"jsapi_ticket={jsapi_ticket}&noncestr={nonce_str}&timestamp={timestamp}&url={sign_url}"
    signature = hashlib.sha1(sign_str.encode()).hexdigest()

    return {
        "appId": WECHAT_APP_ID,
        "timestamp": timestamp,
        "nonceStr": nonce_str,
        "signature": signature,
    }


@router.get("/api/provinces", response_model=ProvinceResp)
async def get_provinces():
    """获取省份列表"""
    provinces = await svc.get_all_provinces()
    return ProvinceResp(provinces=provinces)


@router.get("/api/cities/{province_id}", response_model=CityResp)
async def get_cities(province_id: int):
    """获取城市列表"""
    cities = await svc.get_cities_by_province(province_id)
    return CityResp(cities=cities)


@router.get("/api/available_cities", response_model=CityResp)
async def get_available_cities():
    """获取有客服的城市"""
    cities = await svc.get_available_cities()
    return CityResp(cities=cities)


@router.post("/api/order", response_model=OrderCreateResp)
async def create_order(req: OrderCreateReq, user: dict = Depends(get_auth_user)):
    """创建订单"""
    if not req.province_id:
        raise HTTPException(status_code=400, detail="请选择地区")

    provinces = await svc.get_all_provinces()
    province = next((p for p in provinces if p["id"] == req.province_id), None)
    if not province:
        raise HTTPException(status_code=400, detail="无效的省份")

    region = province["name"]

    # city_id 优先使用前端传值，否则回退到省份第一个城市
    city_id = req.city_id
    if not city_id:
        cities = await svc.get_cities_by_province(req.province_id)
        city_id = cities[0]["id"] if cities else None

    order_id = await svc.create_order(user["id"], region, city_id)
    return OrderCreateResp(order_id=order_id)


@router.post("/api/match/step", response_model=MatchStepResp)
async def match_step(req: MatchStepReq, user: dict = Depends(get_auth_user)):
    """匹配流程"""
    if req.step in (1, 2):
        fake_agents = await svc.get_random_fake_agents(req.step)
        if fake_agents:
            agent = fake_agents[min(req.step - 1, len(fake_agents) - 1)]
        else:
            agent = {"name": "小王", "avatar": "😃", "photo": None}
        return MatchStepResp(
            matched=True,
            name=agent["name"],
            avatar=agent.get("avatar", "😃"),
            photo=agent.get("photo"),
            status="busy",
            real=False,
        )

    if req.step == 3:
        # 获取用户最新 pending 订单
        async with get_pool().acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "SELECT id, city_id, region FROM orders "
                    "WHERE user_id = %s AND status = 'pending' ORDER BY id DESC LIMIT 1",
                    (user["id"],),
                )
                order = await cur.fetchone()

        if not order:
            raise HTTPException(status_code=400, detail="未找到有效订单，请重新下单")

        agent = await svc.get_agent_by_city(order["city_id"])
        if not agent:
            return MatchStepResp(
                matched=False,
                message=f"当前地区「{order['region']}」暂无客服服务，请稍后再试或选择其他地区",
            )

        return MatchStepResp(
            matched=True,
            name=agent["name"],
            avatar="👨‍💼",
            photo=agent.get("photo"),
            status="online",
            real=True,
            agent_id=agent["id"],
            order_id=order["id"],
        )

    raise HTTPException(status_code=400, detail="无效的匹配步骤")


@router.get("/api/agent/qr/{agent_id}", response_model=AgentQrResp)
async def get_agent_qr(agent_id: int, user: dict = Depends(get_auth_user)):
    """获取客服微信二维码"""
    async with get_pool().acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT wechat_qr, wechat_id, photo FROM agents WHERE id = %s AND status = 'active'",
                (agent_id,),
            )
            agent = await cur.fetchone()
    if not agent:
        raise HTTPException(status_code=404, detail="客服不存在")
    return AgentQrResp(
        wechat_qr=agent["wechat_qr"] or "",
        wechat_id=agent["wechat_id"] or "",
        photo=agent.get("photo"),
    )


@router.get("/api/user/orders")
async def get_user_orders(user: dict = Depends(get_auth_user)):
    """获取用户订单列表"""
    orders = await svc.get_user_orders(user["id"])
    return {"orders": orders}


@router.post("/api/payment/confirm", response_model=PaymentConfirmResp)
async def confirm_payment(req: PaymentConfirmReq, user: dict = Depends(get_auth_user)):
    """确认支付"""
    order = await svc.get_order_by_id(req.order_id)
    if not order or order["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="订单不存在")

    if order["status"] in ("paid", "matched"):
        return PaymentConfirmResp(message="订单已完成", status=order["status"])

    await svc.update_order_paid(req.order_id)
    return PaymentConfirmResp(message="支付成功", status="paid")


@router.get("/api/online_count", response_model=OnlineCountResp)
async def online_count():
    """获取在线人数"""
    config = await svc.get_online_config()
    delta = random.randint(-50, 50)
    new_count = max(config["min"], min(config["max"], config["count"] + delta))
    await svc.update_site_config("online_count", str(new_count))
    return OnlineCountResp(online_count=new_count)


@router.get("/api/agreement", response_model=AgreementResp)
def get_agreement():
    """获取用户协议内容"""
    result = svc.get_agreement()
    return AgreementResp(**result)


@router.get("/api/service_pdf")
async def get_service_pdf():
    """获取服务介绍 PDF URL（供前端 PDF 弹窗使用）"""
    from apps.admin_app.service import get_service_pdf as admin_get_pdf
    result = admin_get_pdf()
    return result


@router.get("/api/agreement_pdf")
async def get_agreement_pdf():
    """获取用户协议 PDF URL（供前端 PDF 弹窗使用）"""
    from apps.admin_app.service import get_agreement_pdf as admin_get_agreement_pdf
    result = admin_get_agreement_pdf()
    return result


# ── 用户偏好 ─────────────────────────────────────────────────────────────────
@router.post("/api/preferences", response_model=UserPreferencesResp)
async def save_preferences(req: UserPreferencesReq, user: dict = Depends(get_auth_user)):
    """保存用户服务偏好"""
    pref_id = await svc.save_user_preferences(
        user_id=user["id"],
        province_id=req.province_id,
        city_id=req.city_id,
        prefer_gender=req.prefer_gender,
        prefer_age_range=req.prefer_age_range,
        prefer_service=req.prefer_service,
        prefer_price=req.prefer_price,
    )
    return UserPreferencesResp(id=pref_id)
