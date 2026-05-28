import requests
from models.data_models import APIResponse, Message, Citation
from utils.config import config
from typing import List


class YuanqiHandler:
    """腾讯元器 API 处理器（负责法规检索和案例检索）"""

    def __init__(self):
        self.config = config

    def call_api(self, messages: List[Message], user_id: str, intent: str) -> APIResponse:
        """
        调用腾讯元器 API

        参数：
        - messages: 对话历史消息列表
        - user_id: 用户 ID
        - intent: 意图标签（statute_retrieval / case_retrieval）

        返回：APIResponse 对象
        """

        headers = {
            "Authorization": f"Bearer {self.config.yuanqi_app_key}",
            "Content-Type": "application/json"
        }

        # 格式化消息为元器 API 格式
        formatted_messages = []
        for msg in messages:
            formatted_messages.append({
                "role": msg.role,
                "content": [{"type": "text", "text": msg.text}]
            })

        payload = {
            "assistant_id": self.config.yuanqi_assistant_id,
            "user_id": user_id,
            "stream": False,
            "messages": formatted_messages
        }

        try:
            response = requests.post(
                self.config.yuanqi_url,
                headers=headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            response.encoding = "utf-8"

            # 解析响应
            response_data = response.json()
            text_content = self._extract_text(response_data)

            return APIResponse(
                success=True,
                content=text_content,
                citations=[]  # 暂不提取引用（预留功能）
            )

        except Exception as e:
            return APIResponse(
                success=False,
                content="",
                error_message=f"腾讯元器引擎响应失败: {str(e)}"
            )

    def _extract_text(self, response_data: dict) -> str:
        """从元器响应中提取文本内容"""
        try:
            choices = response_data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                content = message.get("content", "")
                return content.strip()
            return "未返回有效内容"
        except Exception as e:
            return f"解析响应失败: {str(e)}"


# 全局实例
yuanqi_handler = YuanqiHandler()
