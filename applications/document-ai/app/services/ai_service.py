"""
AI 服务模块
封装 DeepSeek API 调用，提供统一的 AI 交互接口
"""
import json
import time
import requests


class AIService:
    """AI 服务类"""
    
    def __init__(self):
        self.api_key = None
        self.api_base = None
        self.model = None
        self.timeout = None
        self.max_retries = None
        self._initialized = False
    
    def _ensure_init(self):
        """确保已初始化（延迟加载）"""
        if self._initialized:
            return
        
        from flask import current_app
        self.api_key = current_app.config.get('DEEPSEEK_API_KEY')
        self.api_base = current_app.config.get('DEEPSEEK_API_BASE', 'https://api.deepseek.com/v1')
        self.model = current_app.config.get('DEEPSEEK_MODEL', 'deepseek-chat')
        self.timeout = current_app.config.get('AI_TIMEOUT', 60)
        self.max_retries = current_app.config.get('AI_MAX_RETRIES', 3)
        self._initialized = True
    
    def _call_api(self, messages, max_tokens=2000, temperature=0.7, retry_count=0):
        """
        调用 DeepSeek API
        """
        from flask import current_app
        from app.utils.logger import get_logger
        logger = get_logger(__name__)
        
        # 延迟初始化
        self._ensure_init()
        
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        data = {
            'model': self.model,
            'messages': messages,
            'max_tokens': max_tokens,
            'temperature': temperature,
            'stream': False
        }
        
        try:
            logger.debug(f'Calling DeepSeek API, attempt {retry_count + 1}')
            
            response = requests.post(
                f'{self.api_base}/chat/completions',
                headers=headers,
                json=data,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            logger.debug('DeepSeek API call successful')
            return response.json()
            
        except requests.exceptions.Timeout:
            logger.warning(f'API timeout, retry {retry_count + 1}/{self.max_retries}')
            if retry_count < self.max_retries:
                time.sleep(2 ** retry_count)
                return self._call_api(messages, max_tokens, temperature, retry_count + 1)
            raise Exception('API 调用超时，请稍后重试')
            
        except requests.exceptions.RequestException as e:
            logger.error(f'API request failed: {str(e)}')
            if retry_count < self.max_retries:
                time.sleep(2 ** retry_count)
                return self._call_api(messages, max_tokens, temperature, retry_count + 1)
            raise Exception(f'API 调用失败: {str(e)}')
    
    def analyze_resume(self, resume_content):
        """分析简历"""
        from flask import current_app
        from app.utils.logger import get_logger
        logger = get_logger(__name__)
        
        # 延迟初始化
        self._ensure_init()
        
        system_prompt = """你是一位资深的 HR 专家和简历优化顾问，拥有 10 年以上招聘经验。

请对简历进行全面分析，从以下维度评估：

1. **结构评分**（0-100分）
2. **内容评分**（0-100分）
3. **格式评分**（0-100分）

请按 JSON 格式返回：

{
    "overall_score": 85,
    "structure_score": 80,
    "content_score": 85,
    "format_score": 90,
    "analysis": "整体评价...",
    "strengths": ["优点1", "优点2"],
    "weaknesses": ["不足1", "不足2"],
    "suggestions": ["建议1", "建议2"],
    "optimized_resume": "优化后的完整简历..."
}"""

        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'请分析以下简历：\n\n{resume_content}'}
        ]
        
        max_tokens = current_app.config.get('RESUME_MAX_TOKENS', 4000)
        temperature = current_app.config.get('RESUME_TEMPERATURE', 0.7)
        
        logger.info('Starting resume analysis')
        
        try:
            response = self._call_api(messages, max_tokens, temperature)
            content = response['choices'][0]['message']['content']
            
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
            else:
                result = json.loads(content)
            
            logger.info('Resume analysis completed')
            return {'success': True, 'data': result}
            
        except Exception as e:
            logger.error(f'Resume analysis failed: {str(e)}')
            return {'success': False, 'error': str(e)}
    
    def detect_aigc(self, paper_content, paper_title=None):
        """AIGC 检测"""
        from flask import current_app
        from app.utils.logger import get_logger
        logger = get_logger(__name__)
        
        # 延迟初始化
        self._ensure_init()
        
        title_info = f"论文标题：{paper_title}\n\n" if paper_title else ""
        
        system_prompt = """你是一位资深的学术论文AIGC检测专家，精通识别AI生成文本的特征。

【检测任务】
仔细分析以下论文，判断其中AI生成内容的比例，要求你极为严格和敏锐。

【核心检测维度】（每项都要逐一分析）

1. **词汇多样性异常**：AI生成文本倾向于使用"高频安全词汇"，词汇丰富度偏低，重复使用"进一步""值得注意的是""综上所述"等过渡词。统计TLT（Type-Token Ratio），低于正常人类写作。

2. **句法结构同质化**：AI偏好使用"主语+谓语+宾语"的标准句式，句子长度分布过于均匀（人类写作长短句交替明显），缺少口语化表达、倒装、省略等变异。

3. **逻辑连接词过度使用**：AI文本中"首先、其次、此外、因此、综上所述"等逻辑词出现频率异常高，且使用位置过于规整（每段开头或转折处）。

4. **语义深度不足**：AI生成的内容表面看起来正确通顺，但缺乏真正的批判性思维和独特见解。论点陈述过于"正确但空洞"，缺少具体案例支撑，分析停留在表面。

5. **引用和文献痕迹**：AI虚构或不精确引用文献的倾向，参考文献格式过于整齐划一，缺少人类写作时偶尔的格式不统一。

6. **数据痕迹**：AI生成的实验数据往往过于"完美"（如精确到小数点后一位的整数式结果），缺少人类实验中常见的不规则数据。

7. **风格一致性异常**：全文写作风格过于统一，缺少人类作者在不同章节可能表现出的风格波动。

8. **领域专业度**：虽然术语使用正确，但缺乏真正的领域洞察，描述停留在教科书级别而非前沿研究级别。

【评分标准】（严格执行）
- 90-100%：几乎整篇由AI生成，AI特征极为明显，几乎无法找到人类写作痕迹
- 70-89%：大部分内容AI生成，少量可能有人工修改，整体AI痕迹明显
- 50-69%：约半数内容疑似AI生成，人类和AI特征混合
- 30-49%：少部分内容疑似AI生成，主体为人类写作
- 0-29%：极少量或无AI特征，基本为人类原创

【重要提醒】
- 不要被论文的"完整性"和"规范性"误导——AI非常擅长生成结构完整的论文
- 不要因为"内容看起来正确"就给低分——AI生成的内容往往逻辑通顺但缺乏深度
- 要重点关注"是否有独特的人类思考痕迹"而不是"内容是否正确"
- 如果找不到明确的个人风格、独特视角或非常规表达，应倾向于高AIGC评分

【返回格式要求】
必须且只能返回纯JSON，不要包含任何其他文字、markdown标记或解释。JSON外面不要加```代码块。

{
    "aigc_score": 85.5,
    "risk_level": "high",
    "analysis_summary": "对整篇论文AIGC特征的综合分析说明，指出具体AI痕迹",
    "suspicious_sections": "列出每个疑似AI生成的段落或句子，并说明具体原因",
    "rewrite_suggestions": "如果需要降低AIGC疑似度的具体改写建议",
    "human_characteristics": "找到的人类写作特征（如果有的话）"
}

risk_level规则：high (70-100), medium (50-69), low (30-49), very_low (0-29)"""

        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'{title_info}请检测以下论文：\n\n{paper_content}'}
        ]
        
        max_tokens = current_app.config.get('PAPER_MAX_TOKENS', 8000)
        temperature = current_app.config.get('PAPER_TEMPERATURE', 0.3)
        
        logger.info('Starting AIGC detection')
        
        try:
            response = self._call_api(messages, max_tokens, temperature)
            content = response['choices'][0]['message']['content']
            
            # Debug: log the raw response
            logger.debug(f'API response content: {content[:500]}')
            
            json_start = content.find('{')
            json_end = content.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                result = json.loads(content[json_start:json_end])
            else:
                # AI 返回了非 JSON 文本，尝试从文本中提取信息
                logger.warning('AI returned non-JSON format, extracting from text')
                result = {
                    'aigc_score': self._extract_score(content),
                    'risk_level': self._extract_risk_level(content),
                    'analysis_summary': content[:1000] if len(content) > 1000 else content,
                    'suspicious_sections': content,
                    'rewrite_suggestions': '',
                    'rewritten_text': ''
                }
            
            logger.info('AIGC detection completed')
            return {'success': True, 'data': result}
            
        except Exception as e:
            logger.error(f'AIGC detection failed: {str(e)}')
            # Debug: log full response for debugging
            if 'response' in locals():
                logger.error(f'Full API response: {response}')
            return {'success': False, 'error': str(e)}
    
    def _extract_score(self, text):
        """从文本中提取分数"""
        import re
        # 尝试匹配 "AIGC 疑似度：75%" 或 "aigc_score: 75" 等模式
        patterns = [
            r'(?:AIGC|aigc)[^0-9]*(\d+(?:\.\d+)?)\s*%?',
            r'(?:疑似度|分数|得分)[^0-9]*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*%'
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return float(match.group(1))
        return 50.0  # 默认中等分数
    
    def _extract_risk_level(self, text):
        """从文本中提取风险等级"""
        text_lower = text.lower()
        if 'high' in text_lower or '高风险' in text:
            return 'high'
        elif 'low' in text_lower or '低风险' in text:
            return 'low'
        return 'medium'  # 默认中风险
    
    def rewrite_text(self, text, style='academic'):
        """文本改写"""
        from app.utils.logger import get_logger
        logger = get_logger(__name__)
        
        style_prompts = {
            'academic': '学术风格',
            'formal': '正式风格',
            'casual': '通俗风格',
            'natural': '自然风格，降低 AI 痕迹'
        }
        
        system_prompt = f"""请改写文本，{style_prompts.get(style, style_prompts['academic'])}。

要求：
- 保持原意
- 改变句式
- 替换词汇
- 增加人性化表达

直接返回改写后的文本。"""

        messages = [
            {'role': 'system', 'content': system_prompt},
            {'role': 'user', 'content': f'改写：\n\n{text}'}
        ]
        
        logger.info(f'Starting text rewrite: {style}')
        
        try:
            response = self._call_api(messages, max_tokens=2000, temperature=0.8)
            rewritten_text = response['choices'][0]['message']['content'].strip()
            logger.info('Text rewrite completed')
            return {'success': True, 'rewritten_text': rewritten_text}
        except Exception as e:
            logger.error(f'Text rewrite failed: {str(e)}')
            return {'success': False, 'error': str(e)}
