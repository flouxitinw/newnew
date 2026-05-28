from tools.base import BaseTool
from api_handlers.deli_handler import deli_handler


class SearchLawsTool(BaseTool):
    """语义检索法律法规。

    Agent 调用此工具查找与用户问题相关的法律条文，获取法规名称、
    效力级别、发布机关和命中法条原文，用于引用法律依据。
    """

    name = "search_laws"
    description = (
        "语义检索 300 万+ 法律法规（含法律、行政法规、部门规章、司法解释等）。"
        "输入法规名称、条款编号或法律问题，返回相关法规列表及命中法条原文。"
        "适用于：查找适用法条、验证法律依据、了解法规效力状态。"
    )
    parameters_schema = {
        "query": {
            "type": "string",
            "description": (
                "法规名称、条款编号或法律问题，"
                "例如：'民法典第1087条'、'工伤保险条例上班途中'、"
                "'深圳小产权房买卖合同相关法律规定'"
            ),
        },
        "page_size": {
            "type": "integer",
            "description": "返回法规数量，默认 5",
            "default": 5,
        },
    }
    required_params = ["query"]

    def run(self, query: str, page_size: int = 5) -> str:
        page_size = min(int(page_size), 10)
        results = deli_handler.search_laws(query, page_size)

        if not results:
            return "未检索到相关法规。"

        if results and "error" in results[0]:
            return results[0]["error"]

        lines = [f"## 法规检索结果（共 {len(results)} 条）\n"]
        for i, law in enumerate(results, 1):
            lines.append(f"### [{i}] {law.get('title', '无标题')}")
            lines.append(f"- 发布机关：{law.get('publisherName') or '未知'}")
            lines.append(f"- 效力级别：{law.get('levelName') or '未知'}")
            lines.append(f"- 效力状态：{law.get('timelinessName') or '未知'}")
            lines.append(f"- 生效日期：{law.get('activeDate') or '未知'}")
            highlights = law.get("highlights") or []
            if highlights:
                lines.append("- 命中条款：")
                for h in highlights:
                    name = h.get("name", "")
                    text = h.get("text", "")
                    lines.append(f"  **{name}**：{text}")
            lines.append(f"- ID：{law.get('id', '')}")
            lines.append("")
        return "\n".join(lines)
