from agents.state import AgentState


def responder_node(state: AgentState) -> AgentState:
    """最终答复节点：格式化并输出最终响应。

    当 reflector 判断质量合格后进入此节点。
    负责附加反思信息（调试模式下）和引用来源摘要。
    """
    response = state.get("final_response", "")
    reflection = state.get("reflection") or {}
    quality_score = state.get("quality_score", 1.0)
    tool_results = state.get("tool_results") or []

    # 追加引用来源摘要（工具调用了哪些数据源）
    sources = _build_sources_summary(tool_results)
    if sources:
        response = response.rstrip() + f"\n\n---\n{sources}"

    return {"final_response": response}


def _build_sources_summary(tool_results: list) -> str:
    """从工具调用记录中提取数据来源摘要。"""
    if not tool_results:
        return ""

    tool_counts: dict = {}
    for r in tool_results:
        name = r.get("tool", "unknown")
        tool_counts[name] = tool_counts.get(name, 0) + 1

    label_map = {
        "search_cases": "得理裁判文书库",
        "search_laws": "得理法律法规库",
        "get_law_detail": "得理法律法规库",
        "get_case_detail": "得理裁判文书库",
        "legal_research": "DeepSeek 法律研究",
        "review_contract": "DeepSeek 合同审查",
        "analyze_case": "DeepSeek 案例分析",
        "generate_document": "DeepSeek 文书生成",
    }

    parts = []
    for tool_name, count in tool_counts.items():
        label = label_map.get(tool_name, tool_name)
        parts.append(f"📎 {label}（调用 {count} 次）")

    return "**数据来源：**" + "  |  ".join(parts)
