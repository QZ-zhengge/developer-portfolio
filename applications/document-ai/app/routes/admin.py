"""
后台管理路由模块
提供管理员功能
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from functools import wraps
from app import db
from app.models.user import User
from app.models.resume import ResumeAnalysis
from app.models.paper import PaperAnalysis

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """管理员权限装饰器"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin:
            flash('您没有权限访问此页面', 'error')
            return redirect(url_for('main.index'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/')
@admin_required
def dashboard():
    """管理后台首页"""
    from datetime import date
    
    # 统计数据
    stats = {
        'total_users': User.query.count(),
        'total_resumes': ResumeAnalysis.query.count(),
        'total_papers': PaperAnalysis.query.count(),
        'today_users': User.query.filter(
            db.func.date(User.created_at) == date.today()
        ).count(),
        'today_resumes': ResumeAnalysis.query.filter(
            db.func.date(ResumeAnalysis.created_at) == date.today()
        ).count(),
        'today_papers': PaperAnalysis.query.filter(
            db.func.date(PaperAnalysis.created_at) == date.today()
        ).count()
    }
    
    # 最近注册用户
    recent_users = User.query.order_by(User.created_at.desc()).limit(10).all()
    
    # 最近分析记录
    recent_resumes = ResumeAnalysis.query.order_by(
        ResumeAnalysis.created_at.desc()
    ).limit(5).all()
    
    recent_papers = PaperAnalysis.query.order_by(
        PaperAnalysis.created_at.desc()
    ).limit(5).all()
    
    return render_template('admin/dashboard.html',
                          stats=stats,
                          recent_users=recent_users,
                          recent_resumes=recent_resumes,
                          recent_papers=recent_papers)


@admin_bp.route('/users')
@admin_required
def users():
    """用户管理"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = User.query
    
    if search:
        query = query.filter(
            db.or_(
                User.username.contains(search),
                User.email.contains(search)
            )
        )
    
    users = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/users.html', users=users, search=search)


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@admin_required
def toggle_user(user_id):
    """启用/禁用用户"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('不能禁用自己的账号', 'error')
        return redirect(url_for('admin.users'))
    
    user.is_active = not user.is_active
    db.session.commit()
    
    status = '启用' if user.is_active else '禁用'
    flash(f'用户 {user.username} 已{status}', 'success')
    
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def delete_user(user_id):
    """删除用户"""
    user = User.query.get_or_404(user_id)
    
    if user.id == current_user.id:
        flash('不能删除自己的账号', 'error')
        return redirect(url_for('admin.users'))
    
    username = user.username
    db.session.delete(user)
    db.session.commit()
    
    flash(f'用户 {username} 已删除', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/resumes')
@admin_required
def resumes():
    """简历分析管理"""
    page = request.args.get('page', 1, type=int)
    
    resume_page = ResumeAnalysis.query.order_by(
        ResumeAnalysis.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('admin/resumes.html', resumes=resume_page)


@admin_bp.route('/papers')
@admin_required
def papers():
    """论文检测管理"""
    page = request.args.get('page', 1, type=int)
    
    paper_page = PaperAnalysis.query.order_by(
        PaperAnalysis.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('admin/papers.html', papers=paper_page)


@admin_bp.route('/system')
@admin_required
def system():
    """系统设置"""
    import os
    import platform
    
    system_info = {
        'python_version': platform.python_version(),
        'platform': platform.platform(),
        'flask_env': current_app.config.get('ENV', 'production'),
        'debug_mode': current_app.debug,
        'upload_folder_resume': current_app.config.get('UPLOAD_FOLDER_RESUME'),
        'upload_folder_paper': current_app.config.get('UPLOAD_FOLDER_PAPER'),
        'max_content_length': current_app.config.get('MAX_CONTENT_LENGTH')
    }
    
    return render_template('admin/system.html', system_info=system_info)
