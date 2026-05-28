import re
from typing import Literal

from agents.state import AgentState

MAX_RETRY = 2  # 最多重试次数


def reflector_node(state: AgentState) -> AgentState:
    """反思节点：对 executor 的输出进行质量自检。

    体现 Reflexion 论文的核心思想：Agent 不只生成答案，还要评估
    自己的答案是否可靠，发现问题时触发重试。

    检查维度：
    1. has_tool_evidence    — 答复是否基于工具检索结果（而非 LLM 自由发挥）
    2. law_citations_grounded — 引用的法条是否来自工具返回的内容
    3. no_fabrication       — 答复中没有明显无来源的编造
    4. content_complete     — 答复是否有实质内容（非空、非错误信息）
    """
    response = state.get("final_response", "")
    tool_results = state.get("tool_results") or []

    checks = {
        "has_tool_evidence": _check_tool_evidence(tool_results),
        "law_citations_grounded": _check_law_grounding(response, tool_results),
        "no_fabrication": _check_no_fabrication(response),
        "content_complete": _check_completeness(response),
    }

    quality_score = sum(checks.values()) / len(checks)

    # 仅在实际会触发重试时才递增计数器，避免计数虚高
    current_retry = state.get("retry_count", 0)
    new_retry = current_retry + 1 if (quality_score < 0.6 and current_retry < MAX_RETRY) else current_retry

    return {
        "reflection": checks,
        "quality_score": quality_score,
        "retry_count": new_retry,
    }


def route_after_reflector(state: AgentState) -> Literal["retry", "end"]:
    """决定反思后的下一步。

    质量分低于阈值且未超过重试上限 → 回到 executor 重试
    否则 → 进入 responder 输出
    """
    retry_count = state.get("retry_count", 0)
    if state.get("quality_score", 1.0) < 0.6 and retry_count < MAX_RETRY:
        return "retry"
    return "end"


# ──────────────────────────────────────────────────────────────────────
# 内部检查函数
# ──────────────────────────────────────────────────────────────────────

def _check_tool_evidence(tool_results: list) -> float:
    """有工具调用结果则得满分，否则 0 分。"""
    return 1.0 if tool_results else 0.0


def _check_law_grounding(response: str, tool_results: list) -> float:
    """检查答复中引用的法条是否能在工具结果中找到来源。

    策略：提取答复里"第X条"格式的引用，查看工具结果里是否有相关条文。
    若没有法条引用则不扣分（有些问题不需要法条）。
    """
    cited = re.findall(r'第[一二三四五六七八九十百\d]+条', response)
    if not cited:
        return 1.0  # 无法条引用，不需要验证

    # 把所有工具结果拼成一段文本用于检查
    tool_text = " ".join(str(r.get("result", "")) for r in tool_results)
    found = sum(1 for c in cited if c in tool_text)
    return found / len(cited) if cited else 1.0


def _check_no_fabrication(response: str) -> float:
    """检查是否有明显的编造信号。

    法律领域常见幻觉：编造不存在的条文编号、虚构案号。
    此处做轻量检查：答复超过 20 字且不含明显错误标记。
    """
    if not response or len(response) < 20:
        return 0.0
    # 如果答复包含工具错误信息，视为低质量
    fabrication_signals = ["工具错误", "执行失败", "检索失败", "获取失败"]
    if any(s in response for s in fabrication_signals):
        return 0.3
    return 1.0


def _check_completeness(response: str) -> float:
    """检查答复是否有实质内容。"""
    if not response:
        return 0.0
    stripped = response.strip()
    if len(stripped) < 50:
        return 0.3
    return 1.0
