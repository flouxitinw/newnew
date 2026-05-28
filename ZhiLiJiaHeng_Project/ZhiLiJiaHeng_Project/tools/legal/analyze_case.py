from tools.base import BaseTool
from api_handlers.deepseek_handler import deepseek_handler


class AnalyzeCaseTool(BaseTool):
    """案例文档分析工具。

    Agent 调用此工具对用户上传的判决书/案例文档进行深度分析，
    输出事实摘要、争议焦点、法条适用、裁判要旨和诉讼建议。
    """

    name = "analyze_case"
    description = (
        "分析用户上传的判决书或案例文档，输出结构化分析报告，"
        "包含：事实摘要（含原文依据）、争议焦点、适用法条、"
        "裁判要旨评述、结论与诉讼建议。"
        "适用于：判决书解读、案件分析、诉讼策略制定。"
        "注意：仅基于文档内容作答，不编造事实。"
    )
    parameters_schema = {
        "document_content": {
            "type": "string",
            "description": "判决书或案例文档的完整文本内容",
        },
        "user_question": {
            "type": "string",
            "description": "用户的具体分析需求",
            "default": "请分析这份文档",
        },
    }
    required_params = ["document_content"]

    def run(self, document_content: str, user_question: str = "请分析这份文档") -> str:
        prompt = (
            f"用户上传的文档内容：\n{document_content}\n\n"
            f"用户问题：{user_question}\n\n"
            "请严格按照以下格式分析，每条结论后必须标注依据：\n"
            "1) 事实摘要\n2) 争议焦点\n3) 相关法律条文与适用理由\n"
            "4) 法院裁判要旨评述\n5) 结论与建议"
        )
        lines = []
        for chunk in deepseek_handler.call_api_stream(prompt, "doc_analysis"):
            lines.append(chunk)
        return "".join(lines) or "案例分析失败，请重试。"
