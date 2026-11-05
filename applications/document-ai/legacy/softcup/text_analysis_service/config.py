"""配置文件 - 支持环境变量覆盖"""

import os

# DeepSeek API 配置（优先级：环境变量 > 代码默认值）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "CHANGE_ME")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 查重配置
SIMHASH_THRESHOLD = float(os.getenv("SIMHASH_THRESHOLD", "0.75"))
COSINE_THRESHOLD = float(os.getenv("COSINE_THRESHOLD", "0.80"))

# AIGC 检测配置
AIGC_PROBABILITY_THRESHOLD = float(os.getenv("AIGC_PROBABILITY_THRESHOLD", "0.7"))

# 通用配置
MAX_TEXT_LENGTH = int(os.getenv("MAX_TEXT_LENGTH", "50000"))

# FastAPI 服务配置
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))