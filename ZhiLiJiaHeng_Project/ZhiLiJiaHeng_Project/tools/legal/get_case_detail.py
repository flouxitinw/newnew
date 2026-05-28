from tools.base import BaseTool
from api_handlers.deli_handler import deli_handler


class GetCaseDetailTool(BaseTool):
    """获取裁判文书全文。

    通常在 search_cases 返回案例列表后，Agent 对其中重要案例
    调用此工具获取完整判决书内容（当事人、事实经过、裁判理由、判决结果）。
    """

    name = "get_case_detail"
    description = (
        "根据案例 ID 获取裁判文书详情（全文）。"
        "使用场景：search_cases 返回案例列表后，对需要深入了解的案例调用此工具获取完整判决书。"
        "返回：标题、法院、案号、裁判日期、案由、案件类型、判决书正文（前 3000 字符）。"
    )
    parameters_schema = {
        "case_id": {
            "type": "string",
            "description": "案例 ID，来自 search_cases 返回结果中的 ID 字段",
        },
    }
    required_params = ["case_id"]

    def run(self, case_id: str) -> str:
        result = deli_handler.get_case_detail(case_id)

        if "error" in result:
            return result["error"]

        lines = [
            f"## {result.get('title', '无标题')}",
            f"- 法院：{result.get('court', '未知')}",
            f"- 案号：{result.get('caseNumber', '未知')}",
            f"- 裁判日期：{result.get('judgementDate', '未知')}",
            f"- 案由：{result.get('cause', '未知')}",
            f"- 案件类型：{result.get('caseType', '未知')}",
            "",
            "### 判决书正文",
            result.get("content", "（无正文内容）"),
        ]
        return "\n".join(lines)
