import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from user_portal import db, config
import sms_config

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import random
import aiomysql

from config import *
from models import *
from db import *
from auth import hash_password, create_access_token, decode_token

security = HTTPBearer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init_db_pool()
    yield


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ---------- 依赖 ----------
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id or payload.get("role") == "agent":
        raise HTTPException(status_code=401, detail="无效的认证令牌")
    user = await db.get_user_by_id(int(user_id))
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user


# ---------- 页面 ----------
@app.get("/", response_class=HTMLResponse)
async def root():
    with open(f"{config.STATIC_DIR}/index.html", "r", encoding="utf-8") as f:
        return f.read()


# ---------- 发送验证码 ----------
@app.post("/api/send_code")
async def send_code(req: SendCodeRequest):
    phone = req.phone
    if not phone or len(phone) != 11:
        raise HTTPException(status_code=400, detail="请输入正确的11位手机号")

    code = str(random.randint(100000, 999999))

    # 发送短信
    try:
        from aliyunsdkcore.client import AcsClient
        from aliyunsdkcore.request import CommonRequest

        client = AcsClient(
            sms_config.ALIBABA_CLOUD_ACCESS_KEY_ID,
            sms_config.ALIBABA_CLOUD_ACCESS_KEY_SECRET,
            sms_config.ALIBABA_CLOUD_REGION_ID
        )

        request = CommonRequest()
        request.set_accept_format('json')
        request.set_domain('dysmsapi.aliyuncs.com')
        request.set_method('POST')
        request.set_protocol_type('https')
        request.set_version('2017-05-25')
        request.set_action_name('SendSms')

        request.add_query_param('PhoneNumbers', phone)
        request.add_query_param('SignName', sms_config.ALIBABA_CLOUD_SIGN_NAME)
        request.add_query_param('TemplateCode', sms_config.ALIBABA_CLOUD_TEMPLATE_CODE)
        request.add_query_param('TemplateParam', f'{{"code":"{code}"}}')

        response = client.do_action(request)
        import json
        resp = json.loads(response.decode('utf-8'))

        if resp.get('Code') != 'OK':
            print(f"[短信发送失败] {resp}")
            raise HTTPException(status_code=500, detail=f"短信发送失败: {resp.get('Message', '未知错误')}")

        print(f"[短信发送成功] 手机号: {phone}, 验证码: {code}")

    except HTTPException:
        raise
    except Exception as e:
        print(f"[短信发送异常] {e}")
        raise HTTPException(status_code=500, detail=f"短信服务异常: {str(e)}")

    # 保存验证码到数据库
    await db.create_verify_code(phone, code)
    return {"message": "验证码已发送"}


# ---------- 手机号验证码登录 ----------
@app.post("/api/login")
async def login(req: LoginWithCodeRequest):
    phone = req.phone
    code = req.code

    if not await db.consume_verify_code(phone, code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")

    user = await db.get_user_by_phone(phone)
    if not user:
        hashed = hash_password(f"phone_{phone}_default")
        username = f"用户{phone[-4:]}"
        user_id = await db.create_user(username, phone, hashed)
        user = await db.get_user_by_id(user_id)

    token = create_access_token(data={"sub": str(user["id"]), "username": user["username"], "role": "user"})
    return {"access_token": token, "token_type": "bearer", "username": user["username"]}


# ---------- 获取省份列表 ----------
@app.get("/api/provinces")
async def get_provinces():
    provinces = await db.get_all_provinces()
    return {"provinces": provinces}


# ---------- 获取城市列表 ----------
@app.get("/api/cities/{province_id}")
async def get_cities(province_id: int):
    cities = await db.get_cities_by_province(province_id)
    return {"cities": cities}


# ---------- 获取可用城市（有客服的） ----------
@app.get("/api/available_cities")
async def get_available_cities():
    cities = await db.get_available_cities()
    return {"cities": cities}


# ---------- 订单 ----------
@app.post("/api/order")
async def create_order_api(order: OrderCreate, user: dict = Depends(get_current_user)):
    if not order.province_id:
        raise HTTPException(status_code=400, detail="请选择地区")
    
    # 获取省份信息
    provinces = await db.get_all_provinces()
    province = next((p for p in provinces if p['id'] == order.province_id), None)
    if not province:
        raise HTTPException(status_code=400, detail="无效的省份")
    
    region = province['name']
    # 获取该省第一个城市作为 city_id
    cities = await db.get_cities_by_province(order.province_id)
    city_id = cities[0]['id'] if cities else None
    
    order_id = await db.create_order(user["id"], region, city_id)
    return {"order_id": order_id, "message": "订单创建成功，请完成支付"}


@app.get("/api/pay/qrcode/{method}")
async def get_pay_qrcode(method: str):
    if method == "wechat":
        return {"qrcode_url": config.WECHAT_QR_URL}
    else:
        raise HTTPException(status_code=400, detail="不支持的支付方式")


# 付款确认API
@app.post("/api/payment/confirm")
async def confirm_payment(payment: PaymentConfirm, user: dict = Depends(get_current_user)):
    order_id = payment.order_id
    order = await db.get_order_by_id(order_id)
    if not order or order["user_id"] != user["id"]:
        raise HTTPException(status_code=404, detail="订单不存在")

    if order["status"] in ("paid", "matched"):
        return {"message": "订单已完成", "status": order["status"]}

    await db.update_order_paid(order_id)
    return {"message": "支付成功", "status": "paid"}


# ---------- 匹配流程 ----------
@app.post("/api/match/step")
async def match_step(req: MatchStepRequest, user: dict = Depends(get_current_user)):
    if req.step == 1:
        # 第一步：从假客服表随机选一个，显示"忙碌中"
        fake_agents = await db.get_random_fake_agents(1)
        if fake_agents:
            agent = fake_agents[0]
            return {
                "matched": True,
                "name": agent["name"],
                "avatar": agent.get("avatar", "😃"),
                "status": "busy",
                "real": False
            }
        return {"matched": True, "name": "小王", "avatar": "😃", "status": "busy", "real": False}

    elif req.step == 2:
        # 第二步：从假客服表随机选一个（不同于第一个），显示"忙碌中"
        fake_agents = await db.get_random_fake_agents(2)
        if len(fake_agents) >= 2:
            agent = fake_agents[1]
        elif fake_agents:
            agent = fake_agents[0]
        else:
            agent = {"name": "小李", "avatar": "😃"}
        return {
            "matched": True,
            "name": agent["name"],
            "avatar": agent.get("avatar", "😃"),
            "status": "busy",
            "real": False
        }

    elif req.step == 3:
        # 第三步：从真客服表选同城市的，显示"在线"
        user_id = user["id"]
        async with db.pool.acquire() as conn:
            async with conn.cursor(aiomysql.DictCursor) as cur:
                await cur.execute(
                    "SELECT id, city_id, region FROM orders WHERE user_id = %s AND status = 'pending' ORDER BY id DESC LIMIT 1",
                    (user_id,)
                )
                order = await cur.fetchone()
                if not order:
                    raise HTTPException(status_code=400, detail="未找到有效订单，请重新下单")

                city_id = order["city_id"]
                region = order["region"]
                agent = await db.get_agent_by_city(city_id)
                if not agent:
                    return {
                        "matched": False,
                        "message": f"当前地区「{region}」暂无客服服务，请稍后再试或选择其他地区"
                    }

                return {
                    "matched": True,
                    "name": agent["name"],
                    "avatar": "👨‍💼",
                    "status": "online",
                    "real": True,
                    "agent_id": agent["id"],
                    "order_id": order["id"]
                }
    else:
        raise HTTPException(status_code=400, detail="无效的匹配步骤")


# ---------- 获取客服微信二维码 ----------
@app.get("/api/agent/wechat_qr/{agent_id}")
async def get_agent_wechat_qr(agent_id: int, user: dict = Depends(get_current_user)):
    async with db.pool.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT wechat_qr, wechat_id FROM agents WHERE id = %s AND status = 'active'",
                (agent_id,)
            )
            agent = await cur.fetchone()
            if not agent:
                raise HTTPException(status_code=404, detail="客服不存在")
            return {
                "wechat_qr": agent["wechat_qr"] or "",
                "wechat_id": agent["wechat_id"] or ""
            }


# ---------- 获取用户订单列表 ----------
@app.get("/api/user/orders")
async def get_user_orders(user: dict = Depends(get_current_user)):
    orders = await db.get_user_orders(user["id"])
    return {"orders": orders}


# ---------- 在线人数 ----------
@app.get("/api/online_count")
async def get_online_count():
    """获取当前显示的在线人数（假数据）"""
    import random
    config = await db.get_online_count()
    current = config['count']

    # 随机波动 ±50
    delta = random.randint(-50, 50)
    new_count = max(config['min'], min(config['max'], current + delta))

    # 更新数据库中的值
    await db.update_site_config('online_count', str(new_count))

    return {"online_count": new_count}