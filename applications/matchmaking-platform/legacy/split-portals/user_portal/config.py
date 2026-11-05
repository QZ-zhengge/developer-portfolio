"""
用户端配置文件
"""
import os

# MySQL 数据库配置
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "CHANGE_ME")
MYSQL_DB = os.getenv("MYSQL_DB", "match_db")

# JWT 配置
SECRET_KEY = os.getenv("ADMIN_SECRET_KEY", "CHANGE_ME")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# CORS 配置
ALLOW_ORIGINS = ["*"]

# 静态文件目录
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")

# 支付二维码URL
WECHAT_QR_URL = "/static/wechat_pay.jpg"