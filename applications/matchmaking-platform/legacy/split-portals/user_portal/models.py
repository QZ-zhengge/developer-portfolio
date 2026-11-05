from pydantic import BaseModel

class SendCodeRequest(BaseModel):
    phone: str

class LoginWithCodeRequest(BaseModel):
    phone: str
    code: str

class Token(BaseModel):
    access_token: str
    token_type: str

class OrderCreate(BaseModel):
    province_id: int

class MatchStepRequest(BaseModel):
    step: int

class PaymentConfirm(BaseModel):
    order_id: int