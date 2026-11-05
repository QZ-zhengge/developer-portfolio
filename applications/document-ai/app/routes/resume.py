"""
简历路由模块
处理简历相关的页面请求
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from app.utils.file_handler import FileHandler
from app.utils.logger import get_logger

resume_bp = Blueprint('resume', __name__)
logger = get_logger(__name__)


def get_resume_service():
    """获取简历服务（延迟加载）"""
    from app.services.resume_service import ResumeService
    return ResumeService()


@resume_bp.route('/')
@login_required
def index():
    """简历优化首页"""
    page = request.args.get('page', 1, type=int)
    
    resume_service = get_resume_service()
    analyses = resume_service.get_user_analyses(current_user.id, page=page, per_page=10)
    stats = resume_service.get_analysis_stats(current_user.id)
    
    return render_template('resume/index.html', analyses=analyses, stats=stats)


@resume_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """上传简历"""
    if request.method == 'GET':
        return render_template('resume/upload.html')
    
    # 处理 POST 请求
    if 'file' not in request.files:
        flash('请选择要上传的文件', 'error')
        return redirect(url_for('resume.upload'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('请选择要上传的文件', 'error')
        return redirect(url_for('resume.upload'))
    
    try:
        # 保存文件
        resume_service = get_resume_service()
        file_info = FileHandler.save_file(
            file,
            current_app.config['UPLOAD_FOLDER_RESUME'],
            current_app.config['ALLOWED_RESUME_EXTENSIONS']
        )
        
        # 创建分析记录
        analysis = resume_service.create_analysis(current_user.id, file_info)
        
        # 异步处理分析
        import threading
        app = current_app._get_current_object()

        def process():
            with app.app_context():
                resume_service.process_analysis(analysis.id)
        
        thread = threading.Thread(target=process)
        thread.start()
        
        flash('简历上传成功，正在分析中...', 'success')
        return redirect(url_for('resume.detail', analysis_id=analysis.id))
        
    except ValueError as e:
        flash(str(e), 'error')
        return redirect(url_for('resume.upload'))
    except Exception as e:
        logger.error(f'Resume upload error: {str(e)}')
        flash(f'上传失败: {str(e)}', 'error')
        return redirect(url_for('resume.upload'))


@resume_bp.route('/detail/<int:analysis_id>')
@login_required
def detail(analysis_id):
    """分析详情页"""
    resume_service = get_resume_service()
    analysis = resume_service.get_analysis_by_id(analysis_id, current_user.id)
    
    if not analysis:
        flash('分析记录不存在', 'error')
        return redirect(url_for('resume.index'))
    
    return render_template('resume/detail.html', analysis=analysis)


@resume_bp.route('/delete/<int:analysis_id>', methods=['POST'])
@login_required
def delete(analysis_id):
    """删除分析记录"""
    resume_service = get_resume_service()
    
    if resume_service.delete_analysis(analysis_id, current_user.id):
        flash('删除成功', 'success')
    else:
        flash('删除失败', 'error')
    
    return redirect(url_for('resume.index'))
