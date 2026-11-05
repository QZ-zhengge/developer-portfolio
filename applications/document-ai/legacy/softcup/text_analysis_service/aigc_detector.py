"""AIGC 检测模块 - 调用 DeepSeek API 检测文本是否由 AI 生成，并给出修改建议"""

from typing import Dict, Any, List

from deepseek_client import DeepSeekClient
import config


class AIGCDetector:
    """
    AIGC 内容检测器

    通过 DeepSeek API 分析文本的语言特征，判断是否由 AI 生成，
    并给出需要修改的部分和具体的修改建议。
    """

    def __init__(
            self,
            api_key: str = None,
            probability_threshold: float = None,
    ):
        """
        初始化 AIGC 检测器

        Args:
            api_key: DeepSeek API 密钥
            probability_threshold: AI 生成概率阈值
        """
        self.client = DeepSeekClient(api_key=api_key, temperature=0.1)
        self.probability_threshold = probability_threshold or config.AIGC_PROBABILITY_THRESHOLD

    def detect_and_advise(self, text: str) -> Dict[str, Any]:
        """
        检测文本是否为 AI 生成，并给出详细的修改建议

        Args:
            text: 待检测的文本内容

        Returns:
            包含检测结果和修改建议的字典
        """
        if not text or len(text.strip()) < 50:
            return {
                "error": "文本内容过短（少于50字符），AIGC 检测需要足够的文本长度",
                "text_length": len(text) if text else 0,
            }

        # 限制文本长度，避免超出 token 限制
        truncated_text = text[:config.MAX_TEXT_LENGTH]

        # 构建系统提示词（强制 JSON 输出）
        system_prompt = """你是一位专业的 AIGC 内容检测专家。你擅长识别文本是否由 AI 生成，并能为用户提供精准的修改建议。
你必须严格输出一个合法的 JSON 对象，不得包含任何 JSON 以外的字符。
输出的 JSON 必须包含以下字段：
- ai_probability: 浮点数，AI 生成概率（0-1之间）
- is_ai_generated: 布尔值，是否判定为 AI 生成
- confidence: 浮点数，检测置信度（0-1）
- analysis: 对象，包含以下子字段：
    - language_patterns: 字符串，AI 语言模式分析
    - unnatural_elements: 字符串，不自然的语言特征
    - semantic_coherence: 字符串，语义连贯性评估
- revision_advice: 对象数组，每个元素包含：
    - original_snippet: 字符串，原文中需要修改的部分（不超过50字）
    - issue_type: 字符串，问题类型（句式重复/表达生硬/逻辑跳跃/用词刻板/缺乏深度）
    - suggestion: 字符串，具体的修改建议
    - revised_example: 字符串，修改后的示例"""

        # 用户提示词
        user_prompt = f"""请检测以下文本是否由 AI 生成，并给出详细的修改建议：

{truncated_text}"""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            result = self.client.chat_json(messages, temperature=0)

            # 标准化输出字段
            ai_prob = result.get("ai_probability", 0.5)
            is_ai = result.get("is_ai_generated", ai_prob >= self.probability_threshold)

            # 根据概率阈值调整判定
            if "error" not in result:
                result["is_ai_generated"] = is_ai
                result["ai_probability"] = ai_prob
                result["verdict"] = "疑似 AI 生成" if is_ai else "疑似人工撰写"

            return result

        except Exception as e:
            return {
                "error": f"API 调用失败: {str(e)}",
                "ai_probability": 0.5,
                "is_ai_generated": None,
                "analysis": {},
                "revision_advice": [],
            }

    def batch_detect(self, texts: List[str]) -> List[Dict[str, Any]]:
        """
        批量检测多段文本

        Args:
            texts: 文本列表

        Returns:
            检测结果列表
        """
        results = []
        for i, text in enumerate(texts):
            print(f"正在检测第 {i + 1}/{len(texts)} 段文本...")
            result = self.detect_and_advise(text)
            results.append(result)
        return results