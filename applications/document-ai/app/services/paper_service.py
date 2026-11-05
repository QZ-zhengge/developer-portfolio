"""
论文 AIGC 检测服务模块
处理论文检测相关的业务逻辑
"""
from flask import current_app
from app import db
from app.models.paper import PaperAnalysis
from app.utils.file_handler import FileHandler
from app.utils.logger import get_logger

logger = get_logger(__name__)


class PaperService:
    """论文检测服务类"""
    
    def __init__(self):
        self.ai_service = None  # 延迟初始化
    
    def _get_ai_service(self):
        """获取 AI 服务（延迟加载）"""
        if self.ai_service is None:
            from app.services.ai_service import AIService
            self.ai_service = AIService()
        return self.ai_service
    
    def get_user_analyses(self, user_id, page=1, per_page=10):
        """获取用户的论文检测列表"""
        return PaperAnalysis.query.filter_by(user_id=user_id)\
            .order_by(PaperAnalysis.created_at.desc())\
            .paginate(page=page, per_page=per_page, error_out=False)
    
    def get_analysis_by_id(self, analysis_id, user_id=None):
        """获取指定检测记录"""
        query = PaperAnalysis.query.filter_by(id=analysis_id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.first()
    
    def get_analysis_stats(self, user_id):
        """获取用户论文检测统计"""
        analyses = PaperAnalysis.query.filter_by(user_id=user_id).all()
        completed = [a for a in analyses if a.status == 'completed']
        
        total = len(analyses)
        avg_score = 0
        
        if completed:
            scores = [a.aigc_score for a in completed if a.aigc_score is not None]
            if scores:
                avg_score = sum(scores) / len(scores)
        
        return {
            'total': total,
            'completed': len(completed),
            'pending': total - len(completed),
            'average_score': round(avg_score, 1)
        }
    
    def create_analysis(self, user_id, file_info, paper_title=None):
        """创建论文检测记录"""
        analysis = PaperAnalysis(
            user_id=user_id,
            paper_title=paper_title,
            original_filename=file_info['original_filename'],
            file_path=file_info['file_path'],
            file_size=file_info.get('file_size'),
            file_type=file_info['file_type'],
            status='pending'
        )
        db.session.add(analysis)
        db.session.commit()
        
        logger.info(f'Created paper analysis: {analysis.id}')
        return analysis
    
    def process_analysis(self, analysis_id):
        """处理论文检测"""
        from app.services.ai_service import AIService
        
        analysis = PaperAnalysis.query.get(analysis_id)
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
            
            # 调用 AI 检测
            ai_service = AIService()
            result = ai_service.detect_aigc(content, analysis.paper_title)
            
            if result['success']:
                data = result['data']
                analysis.aigc_score = data.get('aigc_score', 0)
                analysis.risk_level = data.get('risk_level', 'medium')
                analysis.analysis_result = data.get('analysis_summary', '')
                analysis.suspicious_sections = data.get('suspicious_sections', '')
                analysis.original_text = data.get('original_text', '')
                analysis.rewrite_suggestions = data.get('rewrite_suggestions', '')
                analysis.rewritten_content = data.get('rewritten_text', '')
                analysis.status = 'completed'
                
                logger.info(f'Paper AIGC detection completed: {analysis_id}')
            else:
                analysis.error_message = result.get('error', '未知错误')
                analysis.status = 'failed'
                
                logger.error(f'Paper AIGC detection failed: {analysis_id} - {result.get("error")}')
            
            db.session.commit()
            
        except Exception as e:
            analysis.error_message = str(e)
            analysis.status = 'failed'
            db.session.commit()
            logger.error(f'Paper AIGC detection error: {analysis_id} - {str(e)}')
    
    def delete_analysis(self, analysis_id, user_id):
        """删除检测记录"""
        analysis = self.get_analysis_by_id(analysis_id, user_id)
        if not analysis:
            return False
        
        # 删除文件
        FileHandler.delete_file(analysis.file_path)
        
        db.session.delete(analysis)
        db.session.commit()
        
        logger.info(f'Deleted paper analysis: {analysis_id}')
        return True
    
    def rewrite_section(self, text, style='academic'):
        """改写文本段落"""
        from app.services.ai_service import AIService
        ai_service = AIService()
        return ai_service.rewrite_text(text, style)
