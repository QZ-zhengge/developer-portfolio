"""DeepSeek API 客户端封装 - 支持普通对话和 JSON 模式输出"""

import os
import json
from typing import List, Dict, Any, Optional

# 使用 OpenAI 兼容的 SDK 调用 DeepSeek API
from openai import OpenAI

import config


class DeepSeekClient:
    """DeepSeek API 客户端，封装了基础的 API 调用逻辑"""

    def __init__(
            self,
            api_key: Optional[str] = None,
            base_url: Optional[str] = None,
            model: Optional[str] = None,
            temperature: float = 0.7,
            max_retries: int = 3,
    ):
        """
        初始化 DeepSeek 客户端

        Args:
            api_key: API 密钥，若不传则从 config 读取或环境变量读取
            base_url: API 基础地址
            model: 模型名称
            temperature: 温度参数（0-1），控制输出随机性，建议 0-0.3 用于结构化输出
            max_retries: 最大重试次数
        """
        self.api_key = api_key or config.DEEPSEEK_API_KEY or os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise ValueError("请在 config.py 中设置 DEEPSEEK_API_KEY")

        self.base_url = base_url or config.DEEPSEEK_BASE_URL
        self.model = model or config.DEEPSEEK_MODEL
        self.temperature = temperature
        self.max_retries = max_retries

        # 初始化 OpenAI 兼容客户端
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            max_retries=max_retries,
        )

    def chat(
            self,
            messages: List[Dict[str, str]],
            temperature: Optional[float] = None,
            stream: bool = False,
    ) -> str:
        """
        普通对话模式

        Args:
            messages: 消息列表，格式 [{"role": "user", "content": "..."}]
            temperature: 温度参数，若不传则使用实例默认值
            stream: 是否流式输出

        Returns:
            模型返回的文本内容
        """
        temp = temperature if temperature is not None else self.temperature

        if stream:
            full_content = []
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temp,
                stream=True,
            )
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_content.append(content)
            return "".join(full_content)
        else:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temp,
                stream=False,
            )
            return response.choices[0].message.content

    def chat_json(
            self,
            messages: List[Dict[str, str]],
            temperature: float = 0,
    ) -> Dict[str, Any]:
        """
        JSON 模式对话 - 强制模型输出合法的 JSON 对象

        Args:
            messages: 消息列表
            temperature: 温度参数，JSON 模式下建议设为 0 以确保稳定性

        Returns:
            解析后的 JSON 对象
        """
        temp = temperature if temperature is not None else 0

        # 启用 JSON 输出模式
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temp,
            response_format={"type": "json_object"},
            stream=False,
        )

        content = response.choices[0].message.content

        # 解析 JSON
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            # 如果解析失败，尝试清理后重试
            cleaned = self._clean_json_content(content)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                return {"error": "invalid_json_output", "raw_response": content, "detail": str(e)}

    def _clean_json_content(self, content: str) -> str:
        """清理可能干扰 JSON 解析的额外字符"""
        import re
        # 移除 markdown 代码块标记
        content = re.sub(r'^```json\s*', '', content)
        content = re.sub(r'\s*```$', '', content)
        # 移除首尾空白
        content = content.strip()
        return content