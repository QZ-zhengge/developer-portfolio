"""
主路由模块
处理首页、仪表盘等页面
"""
from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)


def get_resume_service():
    """获取简历服务（延迟加载）"""
    from app.services.resume_service import ResumeService
    return ResumeService()


def get_paper_service():
    """获取论文服务（延迟加载）"""
    from app.services.paper_service import PaperService
    return PaperService()


@main_bp.route('/')
def index():
    """首页"""
    return render_template('main/index.html')


@main_bp.route('/dashboard')
def dashboard():
    """用户仪表盘"""
    from flask_login import login_required, current_user
    
    # 使用 login_required 装饰器
    @login_required
    def _dashboard():
        resume_service = get_resume_service()
        paper_service = get_paper_service()
        
        # 获取统计数据
        resume_stats = resume_service.get_analysis_stats(current_user.id)
        paper_stats = paper_service.get_analysis_stats(current_user.id)
        
        # 获取最近的活动
        recent_resumes = resume_service.get_user_analyses(current_user.id, page=1, per_page=5)
        recent_papers = paper_service.get_user_analyses(current_user.id, page=1, per_page=5)
        
        return render_template('main/dashboard.html',
                              resume_stats=resume_stats,
                              paper_stats=paper_stats,
                              recent_resumes=recent_resumes.items,
                              recent_papers=recent_papers.items)
    
    return _dashboard()


@main_bp.route('/about')
def about():
    """关于页面"""
    return render_template('main/about.html')


@main_bp.route('/api-docs')
def api_docs():
    """API 文档页面"""
    return render_template('main/api_docs.html')
