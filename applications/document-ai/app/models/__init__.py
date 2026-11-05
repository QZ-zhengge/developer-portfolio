"""
数据模型模块
"""
from app.models.user import User
from app.models.resume import ResumeAnalysis
from app.models.paper import PaperAnalysis

__all__ = ['User', 'ResumeAnalysis', 'PaperAnalysis']
