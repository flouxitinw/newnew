import json
from typing import Dict, List

from tools.base import BaseTool


class ToolRegistry:
    """工具注册中心。

    统一管理所有工具的注册、schema 生成和分派执行。
    Agent 的 executor_node 通过此类与工具层交互。
    """

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        self._tools[tool.name] = tool

    def openai_schemas(self) -> List[Dict]:
        """返回所有工具的 OpenAI Function Calling schema 列表，直接传给 LLM。"""
        return [t.to_openai_schema() for t in self._tools.values()]

    def execute(self, name: str, arguments: str | Dict) -> str:
        """执行指定工具。

        arguments 可以是 JSON 字符串（LLM 原始 tool_call）或已解析的 dict。
        返回工具执行结果字符串，作为 ToolMessage 的 content 回传给 LLM。
        """
        if name not in self._tools:
            return f"[工具错误] 未知工具: {name}"
        if isinstance(arguments, str):
            try:
                kwargs = json.loads(arguments)
            except json.JSONDecodeError:
                return f"[工具错误] 参数解析失败: {arguments}"
        else:
            kwargs = arguments
        try:
            return self._tools[name].run(**kwargs)
        except Exception as e:
            return f"[工具错误] {name} 执行失败: {str(e)}"

    def get_tool_names(self) -> List[str]:
        return list(self._tools.keys())

    def __contains__(self, name: str) -> bool:
        return name in self._tools


# 全局注册中心（在 tools/legal/__init__.py 中完成工具注册）
registry = ToolRegistry()
