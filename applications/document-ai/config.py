"""
项目配置文件
所有配置项集中管理，便于二次开发和部署
"""
import os
from datetime import timedelta

# 自动加载 .env 文件
from pathlib import Path
_env_file = Path(__file__).parent / '.env'
if _env_file.exists():
    for line in _env_file.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line and not line.startswith('#') and '=' in line:
            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip()
            if key not in os.environ:  # 环境变量优先
                os.environ.setdefault(key, value)


class Config:
    """基础配置类"""
    
    # 应用基础配置
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'your-secret-key-here-change-in-production'
    
    # 数据库配置
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT') or 3306)
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or 'your_mysql_password'
    MYSQL_DB = os.environ.get('MYSQL_DB') or 'softcup_db'
    
    SQLALCHEMY_DATABASE_URI = f"mysql+pymysql://user:CHANGE_ME@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}?charset=utf8mb4"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # 会话配置
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # 文件上传配置
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
    UPLOAD_FOLDER_RESUME = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'resumes')
    UPLOAD_FOLDER_PAPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads', 'papers')
    ALLOWED_RESUME_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}
    ALLOWED_PAPER_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}
    
    # DeepSeek API 配置
    DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY') or 'your-deepseek-api-key-here'
    DEEPSEEK_API_BASE = os.environ.get('DEEPSEEK_API_BASE') or 'https://api.deepseek.com/v1'
    DEEPSEEK_MODEL = os.environ.get('DEEPSEEK_MODEL') or 'deepseek-chat'
    
    # AI 服务配置
    AI_TIMEOUT = 60  # API 调用超时时间（秒）
    AI_MAX_RETRIES = 3  # 最大重试次数
    
    # 简历分析配置
    RESUME_MAX_TOKENS = 4000
    RESUME_TEMPERATURE = 0.7
    
    # 论文 AIGC 检测配置
    PAPER_MAX_TOKENS = 8000
    PAPER_TEMPERATURE = 0.3
    
    # 分页配置
    ITEMS_PER_PAGE = 10
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL') or 'INFO'
    LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'app.log')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_MAX_BYTES = 10 * 1024 * 1024  # 10MB
    LOG_BACKUP_COUNT = 5


class DevelopmentConfig(Config):
    """开发环境配置"""
    DEBUG = True
    LOG_LEVEL = 'DEBUG'


class ProductionConfig(Config):
    """生产环境配置"""
    DEBUG = False
    LOG_LEVEL = 'WARNING'


class TestingConfig(Config):
    """测试环境配置"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False


# 配置映射
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(env=None):
    """获取配置实例"""
    if env is None:
        env = os.environ.get('FLASK_ENV', 'development')
    return config.get(env, config['default'])()
