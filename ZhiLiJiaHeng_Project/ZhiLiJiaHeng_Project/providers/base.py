from abc import ABC, abstractmethod
from typing import Dict, Iterator, List


class BaseLLMProvider(ABC):
    """LLM Provider 抽象基类。

    统一定义三种调用模式：
    - chat：普通对话，返回完整字符串
    - chat_stream：流式对话，逐 token 产出
    - function_call：携带工具列表的 Function Calling，返回原始响应 dict
    """

    @abstractmethod
    def chat(self, messages: List[Dict], **kwargs) -> str: ...

    @abstractmethod
    def chat_stream(self, messages: List[Dict], **kwargs) -> Iterator[str]: ...

    @abstractmethod
    def function_call(self, messages: List[Dict], tools: List[Dict], **kwargs) -> Dict: ...
