"""简历分析模块 - 分析简历内容并提供详细的优化建议"""

import re
from typing import Dict, Any, List

from deepseek_client import DeepSeekClient
import config


class ResumeAnalyzer:
    """
    简历分析器

    调用 DeepSeek API 对简历进行全面分析，给出细致的优化建议。
    分析维度包括：个人信息、教育背景、工作/实习经历、项目经验、技能、语言能力、格式结构等。
    """

    def __init__(self, api_key: str = None):
        """
        初始化简历分析器

        Args:
            api_key: DeepSeek API 密钥
        """
        self.client = DeepSeekClient(api_key=api_key, temperature=0.2)

    def analyze(self, resume_text: str, target_position: str = None) -> Dict[str, Any]:
        """
        分析简历，给出详细的优化建议

        Args:
            resume_text: 简历文本内容
            target_position: 目标岗位（可选），如 "Python 后端开发工程师"

        Returns:
            包含各项分析结果和优化建议的字典
        """
        if not resume_text or len(resume_text.strip()) < 50:
            return {
                "error": "简历内容过短，请提供完整的简历文本",
                "text_length": len(resume_text) if resume_text else 0,
            }

        truncated_resume = resume_text[:config.MAX_TEXT_LENGTH]

        # 构建系统提示词
        system_prompt = """你是一位资深的人力资源专家和职业发展顾问，具有10年以上中大型企业招聘经验。你擅长分析各类简历，能够从招聘官的角度发现简历中的问题，并提供细致、具体、可操作的优化建议。

你必须严格输出一个合法的 JSON 对象，不得包含任何 JSON 以外的字符。

输出的 JSON 必须包含以下结构：
{
    "overall_assessment": {
        "score": 整数（0-100），简历综合评分,
        "strengths": 字符串数组，列出3-5个突出亮点,
        "weaknesses": 字符串数组，列出3-5个主要问题,
        "ats_readiness": 字符串，ATS系统友好度评估
    },
    "section_analysis": {
        "personal_info": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 },
        "education": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 },
        "experience": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 },
        "projects": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 },
        "skills": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 },
        "additional_info": { "score": 整数, "issues": 字符串数组, "advice": 字符串数组 }
    },
    "detailed_suggestions": [
        {
            "original_text": "原文片段（精确引用原文）",
            "issue": "问题描述（如：用词过于空泛、缺乏量化成果、语法错误、信息重复等）",
            "suggestion": "修改建议（具体说明如何修改）",
            "revised_text": "修改后的示例文本",
            "priority": "优先级（high/medium/low）",
            "category": "类别（content/formatting/wording/quantification）"
        }
    ],
    "optimized_summary": "优化后的自我评价/个人总结（100字以内）",
    "keyword_suggestions": {
        "missing_keywords": 字符串数组（根据目标岗位推断缺失的关键技能词）,
        "recommended_keywords": 字符串数组（建议添加的高频关键词）
    },
    "action_plan": 字符串数组（3-5条优先改进的行动建议）
}"""

        # 构建用户提示词
        user_prompt = f"""请分析以下简历并给出优化建议：

{truncated_resume}"""

        if target_position:
            user_prompt += f"\n\n目标岗位：{target_position}"

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            result = self.client.chat_json(messages, temperature=0)

            # 添加元信息
            result["target_position"] = target_position
            result["text_length"] = len(truncated_resume)

            return result

        except Exception as e:
            return {
                "error": f"API 调用失败: {str(e)}",
                "overall_assessment": {"score": 0, "strengths": [], "weaknesses": []},
                "section_analysis": {},
                "detailed_suggestions": [],
                "optimized_summary": "",
                "keyword_suggestions": {"missing_keywords": [], "recommended_keywords": []},
                "action_plan": [],
            }

    def quick_score(self, resume_text: str) -> Dict[str, Any]:
        """
        快速评分模式 - 只返回综合评分和简要分析

        Args:
            resume_text: 简历文本

        Returns:
            综合评分和简要分析
        """
        system_prompt = """你是简历评分专家。严格输出 JSON，包含：score（0-100整数），brief_analysis（简要分析，不超过200字），top_improvements（3条最重要的改进建议，字符串数组）。"""

        user_prompt = f"""快速评分以下简历：

{resume_text[:8000]}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            return self.client.chat_json(messages, temperature=0)
        except Exception as e:
            return {"error": f"评分失败: {str(e)}", "score": 0, "brief_analysis": "", "top_improvements": []}