"""
简历分析模型
"""
from datetime import datetime
from app import db


class ResumeAnalysis(db.Model):
    """简历分析记录模型"""
    
    __tablename__ = 'resume_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(50))
    
    # 分析结果
    overall_score = db.Column(db.Integer)  # 综合评分 0-100
    structure_score = db.Column(db.Integer)  # 结构评分
    content_score = db.Column(db.Integer)  # 内容评分
    format_score = db.Column(db.Integer)  # 格式评分
    
    # 详细分析结果（JSON 格式存储）
    analysis_result = db.Column(db.Text)  # 完整分析结果
    strengths = db.Column(db.Text)  # 优点
    weaknesses = db.Column(db.Text)  # 不足
    suggestions = db.Column(db.Text)  # 改进建议
    optimized_content = db.Column(db.Text)  # 优化后的简历内容
    
    # 状态
    status = db.Column(db.String(20), default='pending')  # pending/processing/completed/failed
    error_message = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)
    
    def __init__(self, user_id, original_filename, file_path, file_size=None, file_type=None, status=None):
        self.user_id = user_id
        self.original_filename = original_filename
        self.file_path = file_path
        self.file_size = file_size
        self.file_type = file_type
        if status:
            self.status = status
    
    def mark_completed(self, result_data):
        """标记分析完成"""
        self.status = 'completed'
        self.overall_score = result_data.get('overall_score')
        self.structure_score = result_data.get('structure_score')
        self.content_score = result_data.get('content_score')
        self.format_score = result_data.get('format_score')
        self.analysis_result = result_data.get('analysis_result')
        self.strengths = result_data.get('strengths')
        self.weaknesses = result_data.get('weaknesses')
        self.suggestions = result_data.get('suggestions')
        self.optimized_content = result_data.get('optimized_content')
        self.completed_at = datetime.utcnow()
        db.session.commit()
    
    def mark_failed(self, error_message):
        """标记分析失败"""
        self.status = 'failed'
        self.error_message = error_message
        db.session.commit()
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'original_filename': self.original_filename,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'overall_score': self.overall_score,
            'structure_score': self.structure_score,
            'content_score': self.content_score,
            'format_score': self.format_score,
            'strengths': self.strengths,
            'weaknesses': self.weaknesses,
            'suggestions': self.suggestions,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None
        }
    
    def __repr__(self):
        return f'<ResumeAnalysis {self.id}: {self.original_filename}>'
