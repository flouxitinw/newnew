from tools.base import BaseTool
from api_handlers.deli_handler import deli_handler


class GetLawDetailTool(BaseTool):
    """获取法规全文。

    当 search_laws 返回的命中条款摘要不够用时，Agent 调用此工具
    获取完整法规文本（前 3000 字符），用于精确引用条文原文。
    """

    name = "get_law_detail"
    description = (
        "根据法规 ID 获取法规全文（前 3000 字符）。"
        "ID 来自 search_laws 返回结果中的 id 字段。"
        "适用于：需要引用完整条文原文、验证具体条款内容。"
        "注意：ID 有时效性，只能在本次会话内使用。"
    )
    parameters_schema = {
        "law_id": {
            "type": "string",
            "description": "法规唯一标识，来自 search_laws 返回结果的 id 字段",
        }
    }
    required_params = ["law_id"]

    def run(self, law_id: str) -> str:
        result = deli_handler.get_law_detail(law_id)

        if "error" in result:
            return result["error"]

        lines = [
            f"## 法规详情：{result.get('title', '')}",
            f"- 发布机关：{result.get('publisherName', '')}",
            f"- 效力级别：{result.get('levelName', '')}",
            f"- 效力状态：{result.get('timelinessName', '')}",
            f"- 生效日期：{result.get('activeDate', '')}",
            "",
            "### 法规内容",
            result.get("content", "（无内容）"),
        ]
        return "\n".join(lines)
