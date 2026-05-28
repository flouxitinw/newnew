import json
from tools.base import BaseTool
from api_handlers.deli_handler import deli_handler


class SearchCasesTool(BaseTool):
    """语义检索裁判文书。

    Agent 调用此工具查找与用户问题相关的判例，获取案号、法院、
    裁判日期和内容摘要，用于支撑法律论点或了解司法实践倾向。
    """

    name = "search_cases"
    description = (
        "语义检索全国各级法院裁判文书。输入案情描述、争议焦点或法律问题，"
        "返回相关案例列表（含案号、法院、裁判日期、内容摘要）。"
        "适用于：找类案、了解司法实践倾向、为法律论点寻找判例支持。"
    )
    parameters_schema = {
        "query": {
            "type": "string",
            "description": "案情描述、争议焦点或法律问题，例如：'上班途中出车祸工伤认定'",
        },
        "page_size": {
            "type": "integer",
            "description": "返回案例数量，默认 5，最多 10",
            "default": 5,
        },
    }
    required_params = ["query"]

    def run(self, query: str, page_size: int = 5) -> str:
        page_size = min(int(page_size), 10)
        results = deli_handler.search_cases(query, page_size)

        if not results:
            return "未检索到相关案例。"

        if results and "error" in results[0]:
            return results[0]["error"]

        lines = [f"## 案例检索结果（共 {len(results)} 条）\n"]
        for i, c in enumerate(results, 1):
            lines.append(f"### [{i}] {c.get('title', '无标题')}")
            lines.append(f"- 案号：{c.get('caseNumber') or '未知'}")
            lines.append(f"- 法院：{c.get('court') or '未知'}")
            lines.append(f"- 裁判日期：{c.get('judgementDate') or '未知'}")
            lines.append(f"- 类型：{c.get('publishTypeName') or c.get('caseType') or '未知'}")
            content = c.get("content", "").strip()
            if content:
                lines.append(f"- 摘要：{content}")
            lines.append(f"- ID：{c.get('id', '')}")
            lines.append("")
        return "\n".join(lines)
