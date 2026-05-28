from tools.base import BaseTool
from api_handlers.deepseek_handler import deepseek_handler


class GenerateDocumentTool(BaseTool):
    """法律文书生成工具。

    Agent 调用此工具起草合同、协议、起诉状、答辩状等法律文书，
    要求语言规范、要素完整、引用法律依据。
    """

    name = "generate_document"
    description = (
        "起草法律文书，包括合同、协议、起诉状、答辩状、律师函等。"
        "输出语言规范、要素完整的法律文书，必须引用相关法律条文，"
        "并在文末附'材料补充清单'提示用户补充缺失信息。"
        "适用于：起草合同、生成诉讼文书、制作法律文件。"
    )
    parameters_schema = {
        "document_type": {
            "type": "string",
            "description": "文书类型，例如：'劳动合同'、'离婚协议'、'起诉状'、'律师函'",
        },
        "requirements": {
            "type": "string",
            "description": "文书的具体要求和已知信息，例如双方信息、合同标的、特殊条款要求",
        },
        "reference_laws": {
            "type": "string",
            "description": "参考法律条文（可选），来自 search_laws 检索结果",
            "default": "",
        },
    }
    required_params = ["document_type", "requirements"]

    def run(
        self,
        document_type: str,
        requirements: str,
        reference_laws: str = "",
    ) -> str:
        prompt = f"请起草一份{document_type}。\n\n要求和已知信息：\n{requirements}"
        if reference_laws:
            prompt += f"\n\n参考法律依据：\n{reference_laws}"

        lines = []
        for chunk in deepseek_handler.call_api_stream(prompt, "doc_gen"):
            lines.append(chunk)
        return "".join(lines) or "文书生成失败，请重试。"
