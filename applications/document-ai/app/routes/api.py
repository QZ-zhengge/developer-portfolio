"""
API 路由模块
提供 RESTful API 接口
"""
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required, current_user
from functools import wraps
from app.utils.file_handler import FileHandler
from app.utils.logger import get_logger

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')
logger = get_logger(__name__)


def api_response(success=True, data=None, message=None, code=200):
    """统一 API 响应格式"""
    response = {
        'success': success,
        'code': code,
        'message': message,
        'data': data
    }
    return jsonify(response), code


def handle_error(error, code=500):
    """统一错误处理"""
    logger.error(f'API Error: {str(error)}')
    return api_response(success=False, message=str(error), code=code)


def get_resume_service():
    """获取简历服务（延迟加载）"""
    from app.services.resume_service import ResumeService
    return ResumeService()


def get_paper_service():
    """获取论文服务（延迟加载）"""
    from app.services.paper_service import PaperService
    return PaperService()


# ==================== 简历 API ====================

@api_bp.route('/resumes', methods=['GET'])
@login_required
def get_resumes():
    """获取简历列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        resume_service = get_resume_service()
        analyses = resume_service.get_user_analyses(current_user.id, page=page, per_page=per_page)
        
        data = {
            'items': [a.to_dict() for a in analyses.items],
            'total': analyses.total,
            'pages': analyses.pages,
            'current_page': analyses.page,
            'has_next': analyses.has_next,
            'has_prev': analyses.has_prev
        }
        
        return api_response(data=data)
    except Exception as e:
        return handle_error(e)


@api_bp.route('/resumes/<int:analysis_id>', methods=['GET'])
@login_required
def get_resume(analysis_id):
    """获取简历详情"""
    try:
        resume_service = get_resume_service()
        analysis = resume_service.get_analysis_by_id(analysis_id, current_user.id)
        if not analysis:
            return api_response(success=False, message='分析记录不存在', code=404)
        
        return api_response(data=analysis.to_dict())
    except Exception as e:
        return handle_error(e)


@api_bp.route('/resumes', methods=['POST'])
@login_required
def upload_resume():
    """上传简历"""
    try:
        if 'file' not in request.files:
            return api_response(success=False, message='请选择文件', code=400)
        
        file = request.files['file']
        
        # 保存文件
        file_info = FileHandler.save_file(
            file,
            current_app.config['UPLOAD_FOLDER_RESUME'],
            current_app.config['ALLOWED_RESUME_EXTENSIONS']
        )
        
        # 创建分析记录
        resume_service = get_resume_service()
        analysis = resume_service.create_analysis(current_user.id, file_info)
        
        # 异步处理分析
        import threading
        def process():
            with current_app.app_context():
                resume_service.process_analysis(analysis.id)
        
        thread = threading.Thread(target=process)
        thread.start()
        
        return api_response(
            data={'id': analysis.id, 'status': analysis.status},
            message='上传成功，正在分析中'
        )
    except ValueError as e:
        return api_response(success=False, message=str(e), code=400)
    except Exception as e:
        return handle_error(e)


@api_bp.route('/resumes/<int:analysis_id>', methods=['DELETE'])
@login_required
def delete_resume(analysis_id):
    """删除简历分析"""
    try:
        resume_service = get_resume_service()
        if resume_service.delete_analysis(analysis_id, current_user.id):
            return api_response(message='删除成功')
        return api_response(success=False, message='删除失败', code=400)
    except Exception as e:
        return handle_error(e)


# ==================== 论文 API ====================

@api_bp.route('/papers', methods=['GET'])
@login_required
def get_papers():
    """获取论文列表"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        paper_service = get_paper_service()
        analyses = paper_service.get_user_analyses(current_user.id, page=page, per_page=per_page)
        
        data = {
            'items': [a.to_dict() for a in analyses.items],
            'total': analyses.total,
            'pages': analyses.pages,
            'current_page': analyses.page,
            'has_next': analyses.has_next,
            'has_prev': analyses.has_prev
        }
        
        return api_response(data=data)
    except Exception as e:
        return handle_error(e)


@api_bp.route('/papers/<int:analysis_id>', methods=['GET'])
@login_required
def get_paper(analysis_id):
    """获取论文详情"""
    try:
        paper_service = get_paper_service()
        analysis = paper_service.get_analysis_by_id(analysis_id, current_user.id)
        if not analysis:
            return api_response(success=False, message='检测记录不存在', code=404)
        
        return api_response(data=analysis.to_dict())
    except Exception as e:
        return handle_error(e)


@api_bp.route('/papers', methods=['POST'])
@login_required
def upload_paper():
    """上传论文"""
    try:
        if 'file' not in request.files:
            return api_response(success=False, message='请选择文件', code=400)
        
        file = request.files['file']
        paper_title = request.form.get('paper_title', '').strip()
        
        # 保存文件
        file_info = FileHandler.save_file(
            file,
            current_app.config['UPLOAD_FOLDER_PAPER'],
            current_app.config['ALLOWED_PAPER_EXTENSIONS']
        )
        
        # 创建分析记录
        paper_service = get_paper_service()
        analysis = paper_service.create_analysis(
            current_user.id, file_info, paper_title if paper_title else None
        )
        
        # 异步处理分析
        import threading
        def process():
            with current_app.app_context():
                paper_service.process_analysis(analysis.id)
        
        thread = threading.Thread(target=process)
        thread.start()
        
        return api_response(
            data={'id': analysis.id, 'status': analysis.status},
            message='上传成功，正在检测中'
        )
    except ValueError as e:
        return api_response(success=False, message=str(e), code=400)
    except Exception as e:
        return handle_error(e)


@api_bp.route('/papers/<int:analysis_id>', methods=['DELETE'])
@login_required
def delete_paper(analysis_id):
    """删除论文检测"""
    try:
        paper_service = get_paper_service()
        if paper_service.delete_analysis(analysis_id, current_user.id):
            return api_response(message='删除成功')
        return api_response(success=False, message='删除失败', code=400)
    except Exception as e:
        return handle_error(e)


# ==================== 统计 API ====================

@api_bp.route('/stats', methods=['GET'])
@login_required
def get_stats():
    """获取用户统计信息"""
    try:
        resume_service = get_resume_service()
        paper_service = get_paper_service()
        
        resume_stats = resume_service.get_analysis_stats(current_user.id)
        paper_stats = paper_service.get_analysis_stats(current_user.id)
        
        data = {
            'resume': resume_stats,
            'paper': paper_stats,
            'user': current_user.to_dict()
        }
        
        return api_response(data=data)
    except Exception as e:
        return handle_error(e)


# ==================== 改写 API ====================

@api_bp.route('/rewrite', methods=['POST'])
@login_required
def rewrite_text():
    """文本改写接口"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        style = data.get('style', 'academic')
        
        if not text:
            return api_response(success=False, message='文本不能为空', code=400)
        
        paper_service = get_paper_service()
        result = paper_service.rewrite_section(text, style)
        
        if result['success']:
            return api_response(data={'rewritten_text': result['rewritten_text']})
        else:
            return api_response(success=False, message=result.get('error', '改写失败'), code=500)
    except Exception as e:
        return handle_error(e)
