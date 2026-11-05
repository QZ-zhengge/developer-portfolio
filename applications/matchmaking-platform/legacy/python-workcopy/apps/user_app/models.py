"""
apps/user_app/models.py - 用户端 Pydantic 模型

定义所有用户端相关的请求/响应模型，与业务逻辑解耦。
"""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


# ── 请求模型 ─────────────────────────────────────────────────────────────────
class SendCodeReq(BaseModel):
    """发送验证码请求"""
    phone: str = Field(..., min_length=11, max_length=11)


class LoginReq(BaseModel):
    """手机号+验证码登录请求"""
    phone: str = Field(..., min_length=11, max_length=11)
    code: str = Field(..., min_length=6, max_length=6)


class OrderCreateReq(BaseModel):
    """创建订单请求"""
    province_id: int = Field(..., gt=0)


class MatchStepReq(BaseModel):
    """匹配步骤请求"""
    step: int = Field(..., ge=1, le=3)


class PaymentConfirmReq(BaseModel):
    """支付确认请求"""
    order_id: int


# ── 响应模型 ──────────────────────────────────────────────────────────────────
class TokenResp(BaseModel):
    """登录响应"""
    access_token: str
    token_type: str = "bearer"
    username: str


class SendCodeResp(BaseModel):
    """发送验证码响应"""
    message: str = "验证码已发送"


class OrderCreateResp(BaseModel):
    """创建订单响应"""
    order_id: int
    message: str = "订单创建成功"


class MatchStepResp(BaseModel):
    """匹配步骤响应"""
    matched: bool
    name: Optional[str] = None
    avatar: Optional[str] = None
    status: Optional[str] = None
    real: Optional[bool] = None
    message: Optional[str] = None
    agent_id: Optional[int] = None
    order_id: Optional[int] = None


class AgentQrResp(BaseModel):
    """客服二维码响应"""
    wechat_qr: str = ""
    wechat_id: str = ""


class ProvinceResp(BaseModel):
    """省份响应"""
    provinces: list[dict]


class CityResp(BaseModel):
    """城市响应"""
    cities: list[dict]


class OnlineCountResp(BaseModel):
    """在线人数响应"""
    online_count: int


class PaymentConfirmResp(BaseModel):
    """支付确认响应"""
    message: str
    status: str


class AgreementResp(BaseModel):
    """用户协议响应"""
    content: str = ""
    updated_at: Optional[str] = None
