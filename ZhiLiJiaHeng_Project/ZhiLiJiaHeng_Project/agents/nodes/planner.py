import json
import re
from typing import List

from agents.state import AgentState
from providers.deepseek import deepseek_provider

# 字数超过此阈值才触发规划（短问题直接交给 executor 自主 ReAct）
PLAN_THRESHOLD = 60

_PLANNER_SYSTEM = (
    "你是一位资深法律顾问助理，擅长将复杂法律问题拆解为有序分析步骤。分析用户的法律问题，"
    "若涉及多个知识点或多步骤分析，将其分解为2-4个有序子任务；若问题简单直接，返回空数组。\n"
    "子任务示例：\n"
    "  - '检索劳动合同违约金相关裁判文书（近3年最高院/高院案例优先）'\n"
    "  - '查找《劳动合同法》及司法解释相关条文全文'\n"
    "  - '对比案情与类案裁判规则，识别关键差异点'\n"
    "  - '综合材料给出法律意见，附法条依据和案例参考'\n"
    "常见法律工作场景的拆解方向：\n"
    "  合同审查：提取关键条款 → 逐条风险评级 → 引用法条支撑 → 提供修改建议\n"
    "  案例检索：提炼争议焦点 → 检索类案 → 提取裁判要旨 → 对比差异 → 预测结果\n"
    "  文书起草：确认法律依据 → 检索模板/格式要求 → 起草正文 → 检查必备信息\n"
    "  合规检查：确定合规领域 → 逐项比对法规 → 标注风险等级 → 制定整改方案\n"
    "只返回 JSON 数组，不要任何其他文字。"
)


def planner_node(state: AgentState) -> AgentState:
    """规划节点：将复杂法律问题分解为有序子任务列表。

    体现 Plan-and-Execute 思想（Wang et al., 2023）：
    先分解、再执行，避免 ReAct 盲目探索复杂多步骤任务。
    简单问题（短查询）直接返回空 plan，跳过规划开销。
    """
    user_query = _extract_last_human_message(state["messages"])

    if len(user_query.strip()) <= PLAN_THRESHOLD:
        return {"plan": []}

    plan = _generate_plan(user_query)
    return {"plan": plan}


def _extract_last_human_message(messages) -> str:
    for msg in reversed(messages):
        if getattr(msg, "type", "") == "human":
            return msg.content or ""
    return ""


def _generate_plan(query: str) -> List[str]:
    """调用 DeepSeek 将复杂问题分解为子任务列表。"""
    planning_messages = [
        {"role": "system", "content": _PLANNER_SYSTEM},
        {
            "role": "user",
            "content": f"法律问题：{query[:500]}\n\n请返回任务分解（JSON数组）：",
        },
    ]

    try:
        raw = deepseek_provider.chat(planning_messages, temperature=0.0)
        match = re.search(r"\[.*?\]", raw, re.DOTALL)
        if match:
            items = json.loads(match.group())
            return [str(t).strip() for t in items if str(t).strip()][:4]
    except Exception:
        pass

    return []  # 规划失败时降级，executor 自主 ReAct
