"""
论文路由模块
处理论文检测相关的页面请求
"""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required, current_user
from app.utils.file_handler import FileHandler
from app.utils.logger import get_logger

paper_bp = Blueprint('paper', __name__)
logger = get_logger(__name__)


def get_paper_service():
    """获取论文服务（延迟加载）"""
    from app.services.paper_service import PaperService
    return PaperService()


@paper_bp.route('/')
@login_required
def index():
    """论文检测首页"""
    page = request.args.get('page', 1, type=int)
    
    paper_service = get_paper_service()
    analyses = paper_service.get_user_analyses(current_user.id, page=page, per_page=10)
    stats = paper_service.get_analysis_stats(current_user.id)
    
    return render_template('paper/index.html', analyses=analyses, stats=stats)


@paper_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    """上传论文"""
    if request.method == 'GET':
        return render_template('paper/upload.html')
    
    # 处理 POST 请求
    if 'file' not in request.files:
        flash('请选择要上传的文件', 'error')
        return redirect(url_for('paper.upload'))
    
    file = request.files['file']
    
    if file.filename == '':
        flash('请选择要上传的文件', 'error')
        return redirect(url_for('paper.upload'))
    
    paper_title = request.form.get('paper_title', '').strip()
    
    try:
        # 保存文件
        paper_service = get_paper_service()
        file_info = FileHandler.save_file(
            file,
            current_app.config['UPLOAD_FOLDER_PAPER'],
            current_app.config['ALLOWED_PAPER_EXTENSIONS']
        )
        
        # 创建检测记录
        analysis = paper_service.create_analysis(
            current_user.id, file_info, paper_title if paper_title else None
        )
        
        # 异步处理检测
        import threading
        app = current_app._get_current_object()

        def process():
            with app.app_context():
                paper_service.process_analysis(analysis.id)
        
        thread = threading.Thread(target=process)
        thread.start()
        
        flash('论文上传成功，正在检测中...', 'success')
        return redirect(url_for('paper.detail', analysis_id=analysis.id))
        
    except ValueError as e:
        flash(str(e), 'error')
        return redirect(url_for('paper.upload'))
    except Exception as e:
        logger.error(f'Paper upload error: {str(e)}')
        flash(f'上传失败: {str(e)}', 'error')
        return redirect(url_for('paper.upload'))


@paper_bp.route('/detail/<int:analysis_id>')
@login_required
def detail(analysis_id):
    """检测详情页"""
    paper_service = get_paper_service()
    analysis = paper_service.get_analysis_by_id(analysis_id, current_user.id)
    
    if not analysis:
        flash('检测记录不存在', 'error')
        return redirect(url_for('paper.index'))
    
    return render_template('paper/detail.html', analysis=analysis)


@paper_bp.route('/delete/<int:analysis_id>', methods=['POST'])
@login_required
def delete(analysis_id):
    """删除检测记录"""
    paper_service = get_paper_service()
    
    if paper_service.delete_analysis(analysis_id, current_user.id):
        flash('删除成功', 'success')
    else:
        flash('删除失败', 'error')
    
    return redirect(url_for('paper.index'))


@paper_bp.route('/rewrite', methods=['POST'])
@login_required
def rewrite():
    """文本改写"""
    text = request.form.get('text', '').strip()
    style = request.form.get('style', 'academic')
    
    if not text:
        return {'success': False, 'error': '文本不能为空'}
    
    paper_service = get_paper_service()
    result = paper_service.rewrite_section(text, style)
    
    return result
