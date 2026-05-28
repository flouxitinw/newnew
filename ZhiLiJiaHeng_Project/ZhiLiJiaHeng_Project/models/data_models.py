from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Literal, Optional


@dataclass
class Citation:
    """引用来源"""
    source_type: Literal["statute", "case"]
    title: str
    content: str
    reference: str
    url: Optional[str] = None


@dataclass
class Message:
    """单条消息"""
    role: Literal["user", "assistant"]
    text: str
    intent: Optional[str] = None
    citations: List[Citation] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Conversation:
    """对话会话"""
    session_id: str
    title: str
    messages: List[Message] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)


@dataclass
class APIResponse:
    """API 响应统一格式"""
    success: bool
    content: str
    citations: List[Citation] = field(default_factory=list)
    error_message: str = ""
