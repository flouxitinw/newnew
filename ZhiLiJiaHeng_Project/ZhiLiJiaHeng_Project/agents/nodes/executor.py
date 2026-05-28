import json as _json
from typing import Literal

from langchain_core.messages import AIMessage, ToolMessage

from agents.state import AgentState
from tools.registry import registry
from providers.deepseek import deepseek_provider

MAX_TOOL_ROUNDS = 5  # 单次 executor 最多连续调用工具轮数，防止死循环


def executor_node(state: AgentState) -> AgentState:
    """ReAct 执行节点：Thought → Action → Observation 循环。

    核心 Agent 逻辑：
    1. 将当前 messages 连同工具列表发给 DeepSeek（Function Calling）
    2. 若 LLM 返回 tool_calls → 执行工具 → 将结果追加为 ToolMessage → 继续循环
    3. 若 LLM 直接返回文本 → 视为最终答复，退出循环

    这是 ReAct 论文中 Thought/Action/Observation 在代码层的体现：
    - Thought：LLM 内部推理（体现在选择哪个工具及参数）
    - Action：tool_calls 指定的工具调用
    - Observation：ToolMessage 中的工具返回结果
    """
    original_len = len(state["messages"])
    messages = list(state["messages"])
    tool_results = list(state.get("tool_results") or [])
    reasoning_trace = list(state.get("reasoning_trace") or [])
    tools_schema = registry.openai_schemas()

    # 有规划且首次执行（无工具历史）→ 将计划注入为辅助 system 消息
    plan = state.get("plan") or []
    num_injected = 0
    if plan and not tool_results:
        from langchain_core.messages import SystemMessage
        plan_items = "\n".join(f"步骤 {i + 1}：{step}" for i, step in enumerate(plan))
        plan_hint = SystemMessage(content=f"[执行计划]\n{plan_items}\n请按步骤逐一完成，每步可使用相应工具。")
        for i, m in enumerate(messages):
            if getattr(m, "type", "") == "human":
                messages.insert(i, plan_hint)
                num_injected = 1
                break

    for _ in range(MAX_TOOL_ROUNDS):
        # 将消息转为 OpenAI 格式（LangChain message → dict）
        raw_messages = _to_openai_format(messages)

        choice = deepseek_provider.function_call(raw_messages, tools_schema)
        finish_reason = choice.get("finish_reason")
        msg = choice.get("message", {})

        # ── 情况 A：LLM 请求调用工具 ──────────────────────────────
        if finish_reason == "tool_calls" or msg.get("tool_calls"):
            thought = (msg.get("content") or "").strip()
            tool_calls = msg.get("tool_calls") or []

            # 把 LLM 的 assistant 消息追加到消息序列
            ai_msg = AIMessage(
                content=msg.get("content") or "",
                additional_kwargs={"tool_calls": tool_calls},
            )
            messages.append(ai_msg)

            # 依次执行每个工具调用
            for tc in tool_calls:
                fn = tc.get("function", {})
                tool_name = fn.get("name", "")
                arguments = fn.get("arguments", "{}")
                call_id = tc.get("id", tool_name)

                result = registry.execute(tool_name, arguments)

                # 解析参数用于展示
                try:
                    args_display = _json.loads(arguments) if isinstance(arguments, str) else arguments
                except Exception:
                    args_display = {}

                # 记录推理链（Thought/Action/Observation）
                reasoning_trace.append({
                    "thought": thought,
                    "action": tool_name,
                    "args": args_display,
                    "observation": result[:300],
                })
                thought = ""  # thought 只附到本轮第一个工具调用

                # 记录原始结果供 Reflector 验证
                tool_results.append({
                    "tool": tool_name,
                    "arguments": arguments,
                    "result": result[:500],  # 只记录前 500 字
                })

                # ToolMessage 是 LLM 的 Observation
                tool_msg = ToolMessage(
                    content=result,
                    tool_call_id=call_id,
                )
                messages.append(tool_msg)

        # ── 情况 B：LLM 直接给出最终答复 ─────────────────────────
        else:
            final_content = msg.get("content") or ""
            messages.append(AIMessage(content=final_content))
            return {
                "messages": messages[original_len + num_injected:],  # 只追加新消息（operator.add）
                "tool_results": tool_results,
                "reasoning_trace": reasoning_trace,
                "final_response": final_content,
            }

    # 超过最大轮数仍未收到纯文本答复，强制退出
    fallback = "（Agent 达到最大工具调用次数，请简化问题后重试。）"
    messages.append(AIMessage(content=fallback))
    return {
        "messages": messages[original_len + num_injected:],
        "tool_results": tool_results,
        "reasoning_trace": reasoning_trace,
        "final_response": fallback,
    }


def _to_openai_format(messages) -> list:
    """将 LangChain message 对象列表转为 OpenAI API 所需的 dict 列表。"""
    result = []
    for m in messages:
        t = getattr(m, "type", "")
        if t == "human":
            result.append({"role": "user", "content": m.content})
        elif t == "ai":
            entry: dict = {"role": "assistant", "content": m.content or ""}
            tool_calls = (m.additional_kwargs or {}).get("tool_calls")
            if tool_calls:
                entry["tool_calls"] = tool_calls
            result.append(entry)
        elif t == "tool":
            result.append({
                "role": "tool",
                "tool_call_id": m.tool_call_id,
                "content": m.content,
            })
        elif t == "system":
            result.append({"role": "system", "content": m.content})
    return result


def route_after_executor(state: AgentState) -> Literal["reflect", "end"]:
    """决定 executor 执行后的下一步。

    - 有工具调用记录 → 进入 reflector 验证质量
    - 无工具调用（纯 LLM 直答）→ 直接结束
    """
    if state.get("tool_results"):
        return "reflect"
    return "end"
