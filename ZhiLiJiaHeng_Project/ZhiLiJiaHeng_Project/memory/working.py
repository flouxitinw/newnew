from typing import Any, List


class WorkingMemory:
    """工作记忆（短期记忆）管理器。

    负责管理 Agent 当前会话的消息窗口，防止上下文无限增长：
    - 保留最近 MAX_MESSAGES 条消息
    - 超出时调用 LLM 摘要压缩（懒加载，仅在实际超出时触发）

    对应认知科学中的工作记忆概念：容量有限但访问最快，
    与 EpisodicMemory（跨会话经验）形成互补。
    """

    MAX_MESSAGES = 20

    def trim(self, messages: List[Any]) -> List[Any]:
        """裁剪消息序列，保留系统消息 + 最近若干条。"""
        if len(messages) <= self.MAX_MESSAGES:
            return messages

        # 分离 system 消息（始终保留）
        system_msgs = [m for m in messages if getattr(m, "type", "") == "system"]
        other_msgs = [m for m in messages if getattr(m, "type", "") != "system"]

        keep = self.MAX_MESSAGES - len(system_msgs)
        return system_msgs + other_msgs[-keep:]

    def should_compress(self, messages: List[Any]) -> bool:
        return len(messages) > self.MAX_MESSAGES

    def compress(self, messages: List[Any], summarizer_fn) -> List[Any]:
        """压缩超出窗口的消息。

        summarizer_fn 接收消息列表，返回摘要字符串。
        摘要被包装为 system 消息插入队列头部。
        实际调用在 executor_node 中，此处仅定义接口。
        """
        if not self.should_compress(messages):
            return messages

        from langchain_core.messages import SystemMessage

        system_msgs = [m for m in messages if getattr(m, "type", "") == "system"]
        other_msgs = [m for m in messages if getattr(m, "type", "") != "system"]

        # 对溢出部分生成摘要
        overflow = other_msgs[: len(other_msgs) - self.MAX_MESSAGES]
        summary_text = summarizer_fn(overflow)
        summary_msg = SystemMessage(content=f"[历史对话摘要]\n{summary_text}")

        return system_msgs + [summary_msg] + other_msgs[-self.MAX_MESSAGES :]


# 全局实例
working_memory = WorkingMemory()
