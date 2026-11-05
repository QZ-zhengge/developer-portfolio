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
    city_id: Optional[int] = Field(None, description="城市ID")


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
    photo: Optional[str] = None
    status: Optional[str] = None
    real: Optional[bool] = None
    message: Optional[str] = None
    agent_id: Optional[int] = None
    order_id: Optional[int] = None


class AgentQrResp(BaseModel):
    """客服二维码响应"""
    wechat_qr: str = ""
    wechat_id: str = ""
    photo: Optional[str] = None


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


# ── 微信登录模型 ────────────────────────────────────────────────────────────
class WechatPhoneReq(BaseModel):
    """微信静默获取手机号请求（code 由微信 JS-SDK 提供）"""
    code: str = Field(..., description="微信 code，用于换取手机号")


class WechatCheckResp(BaseModel):
    """微信登录环境检测响应"""
    in_wechat: bool = Field(..., description="是否在微信内打开")
    wechat_ready: bool = Field(..., description="微信环境是否可用（已配置 AppID）")
    app_id: Optional[str] = Field(None, description="微信公众号AppID（供前端跳转OAuth使用）")


class WechatPhoneLoginReq(BaseModel):
    """微信手机号登录请求（前端通过 wx.getPhoneNumber 获取 code）"""
    phone: str = Field(..., min_length=11, max_length=11, description="用户授权获取的手机号")
    openid: str = Field(..., description="用户 openid")
    nickname: Optional[str] = Field(None, description="用户昵称")
    avatar: Optional[str] = Field(None, description="用户头像URL")


# ── 用户偏好模型 ────────────────────────────────────────────────────────────
class UserPreferencesReq(BaseModel):
    """用户服务偏好请求"""
    province_id: int = Field(..., gt=0, description="省份ID")
    city_id: int = Field(..., gt=0, description="城市ID")
    prefer_gender: str = Field(..., description="期望性别: male/female")
    prefer_age_range: str = Field(..., description="期望年龄区间")
    prefer_service: str = Field(..., description="线上/线下: online/offline")
    prefer_price: str = Field(..., description="期望价格区间")


class UserPreferencesResp(BaseModel):
    """用户服务偏好响应"""
    id: int
    message: str = "偏好保存成功"
