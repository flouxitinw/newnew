import operator
from typing import Annotated, Any, Dict, List, Optional
from typing_extensions import TypedDict


class AgentState(TypedDict):
    """LangGraph Agent 的全局状态。

    messages 使用 operator.add 作为 reducer，保证多节点追加消息时
    不会覆盖历史记录（LangGraph 约定）。
    其余字段由各节点写入，后续节点直接读取。
    """

    # ReAct 消息序列：HumanMessage / AIMessage / ToolMessage 交替构成推理链
    messages: Annotated[List[Any], operator.add]

    # Planner 输出的子任务列表（简单任务时为空列表）
    plan: List[str]

    # 本轮所有工具调用的原始结果，供 Reflector 验证
    tool_results: List[Dict]

    # Reflector 输出的质量检查结果
    reflection: Dict

    # Reflector 输出的综合质量分（0.0 ~ 1.0）
    quality_score: float

    # Responder 最终格式化的答复文本
    final_response: str

    # 当前重试次数（防止无限循环）
    retry_count: int

    # 每轮 ReAct 循环的 Thought/Action/Observation 记录，供 UI 展示推理过程
    reasoning_trace: List[Dict]
