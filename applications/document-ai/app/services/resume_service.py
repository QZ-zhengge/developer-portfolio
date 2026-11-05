"""
简历服务模块
处理简历相关的业务逻辑
"""
from flask import current_app
from app import db
from app.models.resume import ResumeAnalysis
from app.utils.file_handler import FileHandler
from app.utils.logger import get_logger

logger = get_logger(__name__)


class ResumeService:
    """简历服务类"""
    
    def __init__(self):
        self.ai_service = None  # 延迟初始化
    
    def _get_ai_service(self):
        """获取 AI 服务（延迟加载）"""
        if self.ai_service is None:
            from app.services.ai_service import AIService
            self.ai_service = AIService()
        return self.ai_service
    
    def get_user_analyses(self, user_id, page=1, per_page=10):
        """获取用户的简历分析列表"""
        return ResumeAnalysis.query.filter_by(user_id=user_id)\
            .order_by(ResumeAnalysis.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
    
    def get_analysis_by_id(self, analysis_id, user_id=None):
        """获取指定分析记录"""
        query = ResumeAnalysis.query.filter_by(id=analysis_id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.first()
    
    def get_analysis_stats(self, user_id):
        """获取用户简历统计"""
        analyses = ResumeAnalysis.query.filter_by(user_id=user_id).all()
        completed = [a for a in analyses if a.status == 'completed']
        
        total = len(analyses)
        avg_score = 0
        
        if completed:
            scores = [a.overall_score for a in completed if a.overall_score is not None]
            if scores:
                avg_score = sum(scores) / len(scores)
        
        return {
            'total': total,
            'completed': len(completed),
            'pending': total - len(completed),
            'average_score': round(avg_score, 1)
        }
    
    def create_analysis(self, user_id, file_info):
        """创建简历分析记录"""
        analysis = ResumeAnalysis(
            user_id=user_id,
            original_filename=file_info['original_filename'],
            file_path=file_info['file_path'],
            file_size=file_info.get('file_size'),
            file_type=file_info['file_type'],
            status='pending'
        )
        db.session.add(analysis)
        db.session.commit()
        
        logger.info(f'Created resume analysis: {analysis.id}')
        return analysis
    
    def process_analysis(self, analysis_id):
        """处理简历分析"""
        from app.services.ai_service import AIService
        
        analysis = ResumeAnalysis.query.get(analysis_id)
        if not analysis:
            logger.error(f'Analysis not found: {analysis_id}')
            return
        
        analysis.status = 'processing'
        db.session.commit()
        
        try:
            # 读取文件内容
            content = FileHandler.read_file_content(analysis.file_path)
            if not content:
                raise Exception('无法读取文件内容')
            
            # 调用 AI 分析
            ai_service = AIService()
            result = ai_service.analyze_resume(content)
            
            if result['success']:
                data = result['data']
                analysis.overall_score = data.get('overall_score', 0)
                analysis.structure_score = data.get('structure_score', 0)
                analysis.content_score = data.get('content_score', 0)
                analysis.format_score = data.get('format_score', 0)
                analysis.analysis_result = data.get('analysis', '')
                analysis.strengths = '\n'.join(data.get('strengths', [])) if isinstance(data.get('strengths'), list) else data.get('strengths', '')
                analysis.weaknesses = '\n'.join(data.get('weaknesses', [])) if isinstance(data.get('weaknesses'), list) else data.get('weaknesses', '')
                analysis.suggestions = '\n'.join(data.get('suggestions', [])) if isinstance(data.get('suggestions'), list) else data.get('suggestions', '')
                analysis.optimized_content = data.get('optimized_resume', '')
                analysis.status = 'completed'
                
                logger.info(f'Resume analysis completed: {analysis_id}')
            else:
                analysis.error_message = result.get('error', '未知错误')
                analysis.status = 'failed'
                
                logger.error(f'Resume analysis failed: {analysis_id} - {result.get("error")}')
            
            db.session.commit()
            
        except Exception as e:
            analysis.error_message = str(e)
            analysis.status = 'failed'
            db.session.commit()
            logger.error(f'Resume analysis error: {analysis_id} - {str(e)}')
    
    def delete_analysis(self, analysis_id, user_id):
        """删除分析记录"""
        analysis = self.get_analysis_by_id(analysis_id, user_id)
        if not analysis:
            return False
        
        # 删除文件
        FileHandler.delete_file(analysis.file_path)
        
        db.session.delete(analysis)
        db.session.commit()
        
        logger.info(f'Deleted resume analysis: {analysis_id}')
        return True
