import json
import requests
from models.data_models import APIResponse
from utils.config import config
from typing import Iterator, Literal

TaskType = Literal["legal_research", "doc_gen", "doc_review", "doc_analysis"]


class DeepSeekHandler:
    """DeepSeek API 处理器（负责法律研究、文书生成、合同审查）"""

    def __init__(self):
        self.config = config

    def call_api(self, user_input: str, task_type: TaskType) -> APIResponse:
        """
        调用 DeepSeek API

        参数：
        - user_input: 用户输入
        - task_type: 任务类型（legal_research / doc_gen / doc_review）

        返回：APIResponse 对象
        """

        try:
            content = "".join(self.call_api_stream(user_input, task_type))

            return APIResponse(
                success=True,
                content=content,
                citations=[]  # DeepSeek 不返回引用
            )

        except Exception as e:
            return APIResponse(
                success=False,
                content="",
                error_message=f"DeepSeek 引擎响应失败: {str(e)}"
            )

    def call_api_stream(self, user_input: str, task_type: TaskType) -> Iterator[str]:
        """以流式方式调用 DeepSeek API，并逐块产出文本。"""

        headers = {
            "Authorization": f"Bearer {self.config.deepseek_api_key}",
            "Content-Type": "application/json"
        }

        system_prompt = self.config.system_prompts.get(task_type, "你是一个专业的法律助手。")

        # 对于文档分析（上传的合同/判决文书等），强制使用低温度以减少推测性生成
        temperature = 0.0 if task_type == "doc_analysis" else 0.3

        payload = {
            "model": self.config.deepseek_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            "temperature": temperature
        }

        with requests.post(
            self.config.deepseek_url,
            headers=headers,
            json={**payload, "stream": True},
            stream=True,
            timeout=120
        ) as response:
            response.raise_for_status()
            response.encoding = "utf-8"

            for raw_line in response.iter_lines(decode_unicode=True):
                if not raw_line:
                    continue

                line = raw_line.strip()
                if not line.startswith("data:"):
                    continue

                data = line.removeprefix("data:").strip()
                if data == "[DONE]":
                    break

                try:
                    chunk = json.loads(data)
                except json.JSONDecodeError:
                    continue

                text = self._extract_stream_text(chunk)
                if text:
                    yield text

    def _extract_stream_text(self, chunk: dict) -> str:
        """从流式响应块中提取增量文本。"""

        choices = chunk.get("choices") or []
        if not choices:
            return ""

        choice = choices[0]

        delta = choice.get("delta") or {}
        if isinstance(delta, dict):
            content = delta.get("content")
            if content:
                return str(content)

        message = choice.get("message") or {}
        if isinstance(message, dict):
            content = message.get("content")
            if content:
                return str(content)

        return ""


# 全局实例
deepseek_handler = DeepSeekHandler()
