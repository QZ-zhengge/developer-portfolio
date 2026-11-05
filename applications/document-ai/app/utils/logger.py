"""
日志配置模块
"""
import logging
import logging.handlers
from flask import has_request_context, request


class RequestFormatter(logging.Formatter):
    """自定义日志格式，包含请求信息"""
    
    def format(self, record):
        if has_request_context():
            record.url = request.url
            record.remote_addr = request.remote_addr
            record.method = request.method
        else:
            record.url = None
            record.remote_addr = None
            record.method = None
        return super().format(record)


def setup_logging(app):
    """
    配置应用日志
    
    Args:
        app: Flask 应用实例
    """
    from config import get_config
    config = get_config()
    
    # 创建日志目录
    import os
    log_dir = os.path.dirname(config.LOG_FILE)
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    # 设置日志级别
    log_level = getattr(logging, config.LOG_LEVEL.upper(), logging.INFO)
    
    # 文件处理器（轮转）
    file_handler = logging.handlers.RotatingFileHandler(
        config.LOG_FILE,
        maxBytes=config.LOG_MAX_BYTES,
        backupCount=config.LOG_BACKUP_COUNT,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    
    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    
    # 格式
    if app.debug:
        formatter = RequestFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    else:
        formatter = RequestFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(remote_addr)s] %(message)s'
        )
    
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # 配置根日志
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    # 应用日志
    app.logger.setLevel(log_level)
    
    app.logger.info('Logging setup complete')


def get_logger(name):
    """获取命名日志器"""
    return logging.getLogger(name)
