"""
论文 AIGC 检测模型
"""
from datetime import datetime
from app import db


class PaperAnalysis(db.Model):
    """论文 AIGC 检测记录模型"""
    
    __tablename__ = 'paper_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(50))
    paper_title = db.Column(db.String(500))  # 论文标题
    
    # AIGC 检测结果
    aigc_score = db.Column(db.Float)  # AIGC 疑似度 0-100
    risk_level = db.Column(db.String(20))  # low/medium/high
    
    # 详细分析（JSON 格式存储）
    analysis_result = db.Column(db.Text)  # 完整分析结果
    suspicious_sections = db.Column(db.Text)  # 疑似 AI 生成段落
    original_text = db.Column(db.Text)  # 原文内容
    
    # 降重建议
    rewrite_suggestions = db.Column(db.Text)  # 改写建议
    rewritten_content = db.Column(db.Text)  # 改写后的内容
    
    # 状态
    status = db.Column(db.String(20), default='pending')
    error_message = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    def __init__(self, user_id, original_filename, file_path, paper_title=None, 
                 file_size=None, file_type=None, status=None):
        self.user_id = user_id
        self.original_filename = original_filename
        self.file_path = file_path
        self.paper_title = paper_title
        self.file_size = file_size
        self.file_type = file_type
        if status:
            self.status = status
    
    def mark_completed(self, result_data):
        """标记分析完成"""
        self.status = 'completed'
        self.aigc_score = result_data.get('aigc_score')
        self.risk_level = result_data.get('risk_level')
        self.analysis_result = result_data.get('analysis_result')
        self.suspicious_sections = result_data.get('suspicious_sections')
        self.original_text = result_data.get('original_text')
        self.rewrite_suggestions = result_data.get('rewrite_suggestions')
        self.rewritten_content = result_data.get('rewritten_content')
        self.completed_at = datetime.utcnow()
        db.session.commit()
    
    def mark_failed(self, error_message):
        """标记分析失败"""
        self.status = 'failed'
        self.error_message = error_message
        db.session.commit()
    
    def get_risk_label(self):
        """获取风险等级标签"""
        labels = {
            'low': '低风险',
            'medium': '中风险',
            'high': '高风险'
        }
        return labels.get(self.risk_level, '未知')
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'original_filename': self.original_filename,
            'paper_title': self.paper_title,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'aigc_score': self.aigc_score,
            'risk_level': self.risk_level,
            'risk_label': self.get_risk_label(),
            'suspicious_sections': self.suspicious_sections,
            'rewrite_suggestions': self.rewrite_suggestions,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
    
    def __repr__(self):
        return f'<PaperAnalysis {self.id}: {self.original_filename}>'
