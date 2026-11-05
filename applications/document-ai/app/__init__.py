"""
应用工厂模块
使用工厂模式创建 Flask 应用实例，降低耦合度
"""
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
import os

# 初始化扩展（不绑定应用）
db = SQLAlchemy()
login_manager = LoginManager()
migrate = Migrate()
csrf = CSRFProtect()


def create_app(config_name=None):
    """
    应用工厂函数
    
    Args:
        config_name: 配置环境名称 (development/production/testing)
    
    Returns:
        Flask 应用实例
    """
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    
    # 加载配置
    from config import get_config
    app.config.from_object(get_config(config_name))
    
    # 确保上传目录存在
    os.makedirs(app.config['UPLOAD_FOLDER_RESUME'], exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER_PAPER'], exist_ok=True)
    
    # 初始化扩展
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    
    # 配置登录管理
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '请先登录以访问此页面'
    login_manager.login_message_category = 'info'
    
    # 设置日志
    from app.utils.logger import setup_logging
    setup_logging(app)
    
    # 注册蓝图
    _register_blueprints(app)
    
    # 注册错误处理
    _register_error_handlers(app)
    
    # 注册模板过滤器
    _register_template_filters(app)
    
    # 创建数据库表
    with app.app_context():
        db.create_all()
    
    return app


def _register_blueprints(app):
    """注册所有蓝图"""
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.resume import resume_bp
    from app.routes.paper import paper_bp
    from app.routes.api import api_bp
    from app.routes.admin import admin_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(resume_bp, url_prefix='/resume')
    app.register_blueprint(paper_bp, url_prefix='/paper')
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)


def _register_error_handlers(app):
    """注册错误处理器"""
    
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template, request
        if request.path.startswith('/api/'):
            from app.routes.api import api_response
            return api_response(success=False, message='接口不存在', code=404)
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template, request
        db.session.rollback()
        if request.path.startswith('/api/'):
            from app.routes.api import api_response
            return api_response(success=False, message='服务器内部错误', code=500)
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(403)
    def forbidden_error(error):
        from flask import render_template, request
        if request.path.startswith('/api/'):
            from app.routes.api import api_response
            return api_response(success=False, message='禁止访问', code=403)
        return render_template('errors/403.html'), 403


def _register_template_filters(app):
    """注册模板过滤器"""
    
    @app.template_filter('format_datetime')
    def format_datetime(value, format='%Y-%m-%d %H:%M'):
        """格式化日期时间"""
        if value is None:
            return ''
        return value.strftime(format)
    
    @app.template_filter('truncate_text')
    def truncate_text(value, length=100):
        """截断文本"""
        if len(value) <= length:
            return value
        return value[:length] + '...'
