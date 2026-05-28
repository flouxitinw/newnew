import tools.legal  # noqa: F401 — side-effect: registers all legal tools into registry

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from agents.state import AgentState
from agents.nodes.planner import planner_node
from agents.nodes.executor import executor_node, route_after_executor
from agents.nodes.reflector import reflector_node, route_after_reflector
from agents.nodes.responder import responder_node


def build_agent_graph():
    """构建并编译 LangGraph ReAct + Reflexion Agent 状态图。

    图拓扑（体现论文思想）：
      START → planner → executor ─has_tools→ reflector ─quality_ok→ responder → END
                            ↑                    │ quality_low
                            └──────── retry ─────┘

    - planner：Plan-and-Execute（Wang et al., 2023），复杂问题先分解子任务
    - executor：ReAct 循环（Yao et al., 2023），Thought/Action/Observation
    - reflector：Reflexion 自检（Shinn et al., 2023），质量低则重试
    """
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("executor", executor_node)
    graph.add_node("reflector", reflector_node)
    graph.add_node("responder", responder_node)

    # 入口：先规划，再执行
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "executor")

    # executor 后：有工具调用记录 → reflector 质检；无工具 → 直接 responder
    graph.add_conditional_edges(
        "executor",
        route_after_executor,
        {"reflect": "reflector", "end": "responder"},
    )

    # reflector 后：质量不达标且未超重试上限 → executor 重试；否则 → responder
    graph.add_conditional_edges(
        "reflector",
        route_after_reflector,
        {"retry": "executor", "end": "responder"},
    )

    # 最终出口
    graph.add_edge("responder", END)

    # MemorySaver 提供基于 thread_id 的跨轮会话记忆
    checkpointer = MemorySaver()
    return graph.compile(checkpointer=checkpointer)


# 全局编译好的 Agent 实例（启动时预编译，避免重复构建开销）
agent_graph = build_agent_graph()
