from tools.base import BaseTool
from api_handlers.deepseek_handler import deepseek_handler


class LegalResearchTool(BaseTool):
    """深度法律研究分析。

    Agent 调用此工具对法律问题进行深度解析，包括法理分析、
    裁判规则梳理和实务建议，适合需要专业法律意见的场景。
    """

    name = "legal_research"
    description = (
        "对法律问题进行深度研究分析，输出包含【法律依据】【裁判规则】【结论建议】"
        "三部分的专业法律研究报告。"
        "适用于：法律难题解析、法理研究、复杂案件分析、法律适用争议。"
    )
    parameters_schema = {
        "question": {
            "type": "string",
            "description": "需要深度研究的法律问题",
        },
        "context": {
            "type": "string",
            "description": "补充背景信息（可选），如相关法规检索结果、案例摘要等",
            "default": "",
        },
    }
    required_params = ["question"]

    def run(self, question: str, context: str = "") -> str:
        prompt = question
        if context:
            prompt = f"{question}\n\n参考资料：\n{context}"

        lines = []
        for chunk in deepseek_handler.call_api_stream(prompt, "legal_research"):
            lines.append(chunk)
        return "".join(lines) or "法律研究分析失败，请重试。"
