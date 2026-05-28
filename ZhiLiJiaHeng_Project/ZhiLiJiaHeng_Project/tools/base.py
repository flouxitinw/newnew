from abc import ABC, abstractmethod
from typing import Any, Dict, List


class BaseTool(ABC):
    """工具抽象基类。

    每个子类必须声明 name、description、parameters_schema，
    并实现 run() 方法。Agent 通过 to_openai_schema() 获取
    符合 OpenAI Function Calling 格式的工具描述。
    """

    name: str
    description: str
    # 每个 key 对应一个参数，value 遵循 JSON Schema 格式
    parameters_schema: Dict[str, Any]
    # 声明哪些参数是必填的
    required_params: List[str]

    @abstractmethod
    def run(self, **kwargs) -> str:
        """执行工具逻辑，返回格式化后的字符串（供 LLM 作为 Observation 阅读）。"""

    def to_openai_schema(self) -> Dict:
        """生成 OpenAI Function Calling 格式的工具描述。"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {
                    "type": "object",
                    "properties": self.parameters_schema,
                    "required": getattr(self, "required_params", []),
                },
            },
        }
