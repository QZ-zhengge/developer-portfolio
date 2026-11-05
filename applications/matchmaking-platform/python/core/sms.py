"""
core/sms.py - 阿里云短信服务

封装短信发送逻辑，与业务逻辑解耦。
依赖 core.config 中的短信配置。
"""
from __future__ import annotations

import json
from typing import Dict, Any

from core.config import (
    SMS_ACCESS_KEY_ID, SMS_ACCESS_KEY_SECRET,
    SMS_SIGN_NAME, SMS_TEMPLATE_CODE, SMS_REGION_ID,
)
from core.exceptions import SmsException


def send_verify_code(phone: str, code: str) -> Dict[str, Any]:
    """
    发送短信验证码

    Args:
        phone: 11位手机号
        code: 6位验证码

    Returns:
        阿里云 API 响应 dict

    Raises:
        SmsException: 短信发送失败时抛出
    """
    if not SMS_ACCESS_KEY_ID or not SMS_ACCESS_KEY_SECRET:
        raise SmsException("短信服务未配置（缺少 AccessKey）")

    try:
        from aliyunsdkcore.client import AcsClient
        from aliyunsdkcore.request import CommonRequest

        client = AcsClient(
            SMS_ACCESS_KEY_ID,
            SMS_ACCESS_KEY_SECRET,
            SMS_REGION_ID,
        )

        request = CommonRequest()
        request.set_accept_format("json")
        request.set_domain("dysmsapi.aliyuncs.com")
        request.set_method("POST")
        request.set_protocol_type("https")
        request.set_version("2017-05-25")
        request.set_action_name("SendSms")

        request.add_query_param("PhoneNumbers", phone)
        request.add_query_param("SignName", SMS_SIGN_NAME)
        request.add_query_param("TemplateCode", SMS_TEMPLATE_CODE)
        request.add_query_param("TemplateParam", json.dumps({"code": code}))

        response = client.do_action(request)
        resp = json.loads(response.decode("utf-8"))

        if resp.get("Code") != "OK":
            raise SmsException(f"短信发送失败: {resp.get('Message', '未知错误')}")

        return resp

    except SmsException:
        raise
    except Exception as e:
        raise SmsException(f"短信服务异常: {str(e)}")
