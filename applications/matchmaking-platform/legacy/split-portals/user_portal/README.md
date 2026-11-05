# 用户端

## 快速开始

```bash
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## API

- `POST /api/send_code` - 发送验证码
- `POST /api/login` - 手机验证码登录
- `GET /api/provinces` - 获取省份列表
- `GET /api/cities/{province_id}` - 获取城市列表
- `POST /api/order` - 创建订单
- `GET /api/pay/qrcode/{method}` - 获取支付二维码
- `POST /api/payment/confirm` - 确认支付
- `POST /api/match/step` - 匹配步骤
- `GET /api/agent/wechat_qr/{agent_id}` - 获取客服微信二维码