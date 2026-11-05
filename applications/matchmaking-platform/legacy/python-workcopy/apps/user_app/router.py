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
    """发送短信验证码"""
    if not req.phone or len(req.phone) != 11:
        raise HTTPException(status_code=400, detail="请输入正确的11位手机号")

    code = str(random.randint(100000, 999999))

    try:
        send_verify_code(req.phone, code)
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
            agent = {"name": "小王", "avatar": "😃"}
        return MatchStepResp(
            matched=True,
            name=agent["name"],
            avatar=agent.get("avatar", "😃"),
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
                "SELECT wechat_qr, wechat_id FROM agents WHERE id = %s AND status = 'active'",
                (agent_id,),
            )
            agent = await cur.fetchone()
    if not agent:
        raise HTTPException(status_code=404, detail="客服不存在")
    return AgentQrResp(
        wechat_qr=agent["wechat_qr"] or "",
        wechat_id=agent["wechat_id"] or "",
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
