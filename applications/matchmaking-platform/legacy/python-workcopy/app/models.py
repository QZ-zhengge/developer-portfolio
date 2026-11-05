"""
app/models.py - 旧模块兼容层

此文件已废弃，Pydantic 模型迁移到 apps/user_app/models.py 和 apps/admin_app/models.py
"""
from apps.user_app.models import (
    SendCodeReq, LoginReq, OrderCreateReq, MatchStepReq,
)
from apps.admin_app.models import (
    AdminLoginReq, TableUpdateReq, TableInsertReq, OnlineConfigReq,
)

__all__ = [
    "SendCodeReq", "LoginReq", "OrderCreateReq", "MatchStepReq",
    "AdminLoginReq", "TableUpdateReq", "TableInsertReq", "OnlineConfigReq",
]
