from tools.base import BaseTool
from api_handlers.deepseek_handler import deepseek_handler


class ReviewContractTool(BaseTool):
    """合同审查工具。

    Agent 调用此工具对合同文本进行风险分级审查，
    识别高/中/低风险条款并给出修改建议。
    """

    name = "review_contract"
    description = (
        "对合同/协议文本进行专业风险审查。识别高/中/低三级风险条款，"
        "检查必备条款完整性，输出【风险点|原文|建议|修改参考】表格和综合评分。"
        "适用于：合同审查、协议风险评估、条款合规检查。"
    )
    parameters_schema = {
        "contract_content": {
            "type": "string",
            "description": "合同或协议的完整文本内容",
        },
        "user_question": {
            "type": "string",
            "description": "用户的具体审查需求（可选），如'重点看违约条款'",
            "default": "请全面审查这份合同",
        },
    }
    required_params = ["contract_content"]

    def run(self, contract_content: str, user_question: str = "请全面审查这份合同") -> str:
        prompt = (
            f"用户上传的合同内容：\n{contract_content}\n\n"
            f"用户需求：{user_question}"
        )
        lines = []
        for chunk in deepseek_handler.call_api_stream(prompt, "doc_review"):
            lines.append(chunk)
        return "".join(lines) or "合同审查失败，请重试。"
