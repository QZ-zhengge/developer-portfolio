"""文本分析服务 - 论文查重 + AIGC 检测 + 简历分析"""

from deepseek_client import DeepSeekClient
from plagiarism_detector import PlagiarismDetector
from aigc_detector import AIGCDetector
from resume_analyzer import ResumeAnalyzer
import config

__version__ = "1.0.0"

__all__ = [
    "DeepSeekClient",
    "PlagiarismDetector",
    "AIGCDetector",
    "ResumeAnalyzer",
    "config",
]


def create_detector(api_key: str = None, **kwargs):
    """快捷工厂函数 - 创建所有检测器实例

    Args:
        api_key: DeepSeek API 密钥（可不传，从 config 读取）

    Returns:
        包含所有检测器实例的字典
    """
    key = api_key or config.DEEPSEEK_API_KEY
    return {
        "plagiarism": PlagiarismDetector(
            simhash_threshold=kwargs.get("simhash_threshold", config.SIMHASH_THRESHOLD),
            cosine_threshold=kwargs.get("cosine_threshold", config.COSINE_THRESHOLD),
        ),
        "aigc": AIGCDetector(
            api_key=key,
            probability_threshold=kwargs.get("aigc_threshold", config.AIGC_PROBABILITY_THRESHOLD),
        ),
        "resume": ResumeAnalyzer(api_key=key),
    }