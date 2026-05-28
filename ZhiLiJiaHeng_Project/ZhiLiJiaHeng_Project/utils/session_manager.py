import json
import uuid
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import streamlit as st

from models.contract_analysis import (
    CaseAnalysis,
    ComplianceItem,
    ContractAnalysis,
    DisputeFocus,
    FactSummaryItem,
    JudicialOpinionItem,
    KeyEntity,
    LegalArticleItem,
    LegalBasis,
    RiskItem,
    SuggestionItem,
)
from models.data_models import Citation, Conversation, Message


class SessionManager:
    """会话状态管理器"""

    def __init__(self):
        self.storage_file = Path(__file__).resolve().parents[1] / ".app_state" / "conversation_state.json"
        self._initialize_state()

    def _initialize_state(self):
        """初始化 session_state"""
        if "user_id" not in st.session_state:
            st.session_state.user_id = f"user_{uuid.uuid4().hex[:8]}"

        if "conversations" not in st.session_state:
            st.session_state.conversations = []

        if "current_conversation_id" not in st.session_state:
            st.session_state.current_conversation_id = None

        if "current_citations" not in st.session_state:
            st.session_state.current_citations = []

        # 按会话保存合同分析结果，避免不同会话互相污染
        if "contract_analysis_by_conversation" not in st.session_state:
            st.session_state.contract_analysis_by_conversation = {}

        # 按会话保存上传文档与上传面板显示状态
        if "uploaded_document_by_conversation" not in st.session_state:
            st.session_state.uploaded_document_by_conversation = {}

        if "show_contract_upload_by_conversation" not in st.session_state:
            st.session_state.show_contract_upload_by_conversation = {}

        # 当前会话的看板缓存（供 UI 直接渲染）
        if "contract_analysis" not in st.session_state:
            st.session_state.contract_analysis = None

        # 当前会话文档/上传面板缓存（兼容现有 UI 读取）
        if "uploaded_document" not in st.session_state:
            st.session_state.uploaded_document = None

        if "show_contract_upload" not in st.session_state:
            st.session_state.show_contract_upload = False

        if "_conversation_state_loaded" not in st.session_state:
            st.session_state._conversation_state_loaded = False

        if not st.session_state._conversation_state_loaded:
            self._load_state_from_disk()
            st.session_state._conversation_state_loaded = True

    def _serialize_datetime(self, value: datetime) -> str:
        return value.isoformat()

    def _deserialize_datetime(self, value: str) -> datetime:
        return datetime.fromisoformat(value)

    def _citation_to_dict(self, citation: Citation) -> Dict[str, Any]:
        return asdict(citation)

    def _citation_from_dict(self, data: Dict[str, Any]) -> Citation:
        return Citation(**data)

    def _message_to_dict(self, message: Message) -> Dict[str, Any]:
        return {
            "role": message.role,
            "text": message.text,
            "intent": message.intent,
            "citations": [self._citation_to_dict(item) for item in message.citations],
            "timestamp": self._serialize_datetime(message.timestamp),
        }

    def _message_from_dict(self, data: Dict[str, Any]) -> Message:
        return Message(
            role=data["role"],
            text=data["text"],
            intent=data.get("intent"),
            citations=[self._citation_from_dict(item) for item in data.get("citations", [])],
            timestamp=self._deserialize_datetime(data["timestamp"]),
        )

    def _conversation_to_dict(self, conversation: Conversation) -> Dict[str, Any]:
        return {
            "session_id": conversation.session_id,
            "title": conversation.title,
            "messages": [self._message_to_dict(message) for message in conversation.messages],
            "created_at": self._serialize_datetime(conversation.created_at),
            "updated_at": self._serialize_datetime(conversation.updated_at),
        }

    def _conversation_from_dict(self, data: Dict[str, Any]) -> Conversation:
        return Conversation(
            session_id=data["session_id"],
            title=data["title"],
            messages=[self._message_from_dict(message) for message in data.get("messages", [])],
            created_at=self._deserialize_datetime(data["created_at"]),
            updated_at=self._deserialize_datetime(data["updated_at"]),
        )

    def _contract_analysis_to_dict(self, analysis: ContractAnalysis) -> Dict[str, Any]:
        return {
            "key_entities": [asdict(item) for item in analysis.key_entities],
            "risks": [asdict(item) for item in analysis.risks],
            "compliance_items": [asdict(item) for item in analysis.compliance_items],
            "legal_bases": [asdict(item) for item in analysis.legal_bases],
            "overall_score": analysis.overall_score,
            "summary": analysis.summary,
        }

    def _contract_analysis_from_dict(self, data: Dict[str, Any]) -> ContractAnalysis:
        return ContractAnalysis(
            key_entities=[KeyEntity(**item) for item in data.get("key_entities", [])],
            risks=[RiskItem(**item) for item in data.get("risks", [])],
            compliance_items=[ComplianceItem(**item) for item in data.get("compliance_items", [])],
            legal_bases=[LegalBasis(**item) for item in data.get("legal_bases", [])],
            overall_score=data.get("overall_score", 0),
            summary=data.get("summary", ""),
        )

    def _case_analysis_to_dict(self, analysis: CaseAnalysis) -> Dict[str, Any]:
        """将案例分析对象转换为字典"""
        return {
            "fact_summary": [asdict(item) for item in analysis.fact_summary],
            "dispute_focus": [asdict(item) for item in analysis.dispute_focus],
            "legal_articles": [asdict(item) for item in analysis.legal_articles],
            "judicial_opinions": [asdict(item) for item in analysis.judicial_opinions],
            "conclusion": analysis.conclusion,
            "suggestions": [asdict(item) for item in analysis.suggestions],
            "case_title": analysis.case_title,
            "summary": analysis.summary,
        }

    def _case_analysis_from_dict(self, data: Dict[str, Any]) -> CaseAnalysis:
        """从字典还原案例分析对象"""
        return CaseAnalysis(
            fact_summary=[FactSummaryItem(**item) for item in data.get("fact_summary", [])],
            dispute_focus=[DisputeFocus(**item) for item in data.get("dispute_focus", [])],
            legal_articles=[LegalArticleItem(**item) for item in data.get("legal_articles", [])],
            judicial_opinions=[JudicialOpinionItem(**item) for item in data.get("judicial_opinions", [])],
            conclusion=data.get("conclusion", ""),
            suggestions=[SuggestionItem(**item) for item in data.get("suggestions", [])],
            case_title=data.get("case_title", ""),
            summary=data.get("summary", ""),
        )

    def _analysis_to_dict(self, analysis) -> Dict[str, Any]:
        """统一的分析结果转字典方法"""
        if isinstance(analysis, ContractAnalysis):
            return {
                "type": "contract",
                "data": self._contract_analysis_to_dict(analysis)
            }
        elif isinstance(analysis, CaseAnalysis):
            return {
                "type": "case",
                "data": self._case_analysis_to_dict(analysis)
            }
        return None

    def _analysis_from_dict(self, data: Dict[str, Any]):
        """统一的字典转分析结果方法"""
        if not data:
            return None

        analysis_type = data.get("type")
        analysis_data = data.get("data", {})

        if analysis_type == "contract":
            return self._contract_analysis_from_dict(analysis_data)
        elif analysis_type == "case":
            return self._case_analysis_from_dict(analysis_data)
        return None

    def _load_state_from_disk(self):
        """从磁盘恢复会话状态。"""
        if not self.storage_file.exists():
            return

        try:
            with self.storage_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except Exception:
            return

        st.session_state.conversations = [
            self._conversation_from_dict(item)
            for item in data.get("conversations", [])
        ]
        st.session_state.current_conversation_id = data.get("current_conversation_id")

        st.session_state.uploaded_document_by_conversation = data.get("uploaded_document_by_conversation", {})
        st.session_state.show_contract_upload_by_conversation = data.get("show_contract_upload_by_conversation", {})

        # 兼容旧版本全局 uploaded_document
        legacy_uploaded_document = data.get("uploaded_document")

        st.session_state.contract_analysis_by_conversation = {}
        for conversation_id, analysis_data in data.get("contract_analysis_by_conversation", {}).items():
            if not isinstance(analysis_data, dict):
                continue
            if "type" in analysis_data:
                st.session_state.contract_analysis_by_conversation[conversation_id] = self._analysis_from_dict(analysis_data)
            else:
                st.session_state.contract_analysis_by_conversation[conversation_id] = self._contract_analysis_from_dict(analysis_data)

        if st.session_state.current_conversation_id not in {item.session_id for item in st.session_state.conversations}:
            st.session_state.current_conversation_id = st.session_state.conversations[0].session_id if st.session_state.conversations else None

        # 旧数据迁移：把全局文档迁移到当前会话
        if legacy_uploaded_document and st.session_state.current_conversation_id:
            st.session_state.uploaded_document_by_conversation.setdefault(
                st.session_state.current_conversation_id,
                legacy_uploaded_document,
            )

        st.session_state.current_citations = []
        current_conversation = next(
            (item for item in st.session_state.conversations if item.session_id == st.session_state.current_conversation_id),
            None,
        )
        if current_conversation:
            st.session_state.contract_analysis = st.session_state.contract_analysis_by_conversation.get(
                current_conversation.session_id
            )
            st.session_state.uploaded_document = st.session_state.uploaded_document_by_conversation.get(
                current_conversation.session_id
            )
            st.session_state.show_contract_upload = st.session_state.show_contract_upload_by_conversation.get(
                current_conversation.session_id,
                False,
            )
        else:
            st.session_state.contract_analysis = None
            st.session_state.uploaded_document = None
            st.session_state.show_contract_upload = False

    def _save_state_to_disk(self):
        """将会话状态保存到磁盘。"""
        try:
            self.storage_file.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "conversations": [self._conversation_to_dict(item) for item in st.session_state.conversations],
                "current_conversation_id": st.session_state.current_conversation_id,
                "uploaded_document_by_conversation": st.session_state.get("uploaded_document_by_conversation", {}),
                "show_contract_upload_by_conversation": st.session_state.get("show_contract_upload_by_conversation", {}),
                "contract_analysis_by_conversation": {
                    conversation_id: self._analysis_to_dict(analysis)
                    for conversation_id, analysis in st.session_state.contract_analysis_by_conversation.items()
                    if analysis is not None
                },
            }
            with self.storage_file.open("w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def create_new_conversation(self) -> Conversation:
        """创建新对话"""
        self._initialize_state()

        conversation_id = f"conv_{uuid.uuid4().hex[:8]}"
        conversation = Conversation(
            session_id=conversation_id,
            title="新对话"
        )

        st.session_state.conversations.insert(0, conversation)
        st.session_state.current_conversation_id = conversation_id
        st.session_state.current_citations = []
        st.session_state.contract_analysis = None
        st.session_state.uploaded_document = None
        st.session_state.show_contract_upload = False

        self._save_state_to_disk()

        return conversation

    def get_current_conversation(self) -> Optional[Conversation]:
        """获取当前对话"""
        self._initialize_state()

        if not st.session_state.current_conversation_id:
            return None

        for conv in st.session_state.conversations:
            if conv.session_id == st.session_state.current_conversation_id:
                return conv

        return None

    def get_all_conversations(self) -> List[Conversation]:
        """获取所有对话列表"""
        self._initialize_state()
        return st.session_state.conversations

    def switch_conversation(self, conversation_id: str):
        """切换对话"""
        self._initialize_state()
        st.session_state.current_conversation_id = conversation_id
        self._update_current_citations()
        st.session_state.contract_analysis = self.get_current_conversation_analysis()
        st.session_state.uploaded_document = self.get_current_uploaded_document()
        st.session_state.show_contract_upload = self.get_current_show_contract_upload()
        self._save_state_to_disk()

    def rename_conversation(self, conversation_id: str, new_title: str):
        """重命名对话"""
        self._initialize_state()

        new_title = (new_title or "").strip()
        if not new_title:
            return

        conversation = next((item for item in st.session_state.conversations if item.session_id == conversation_id), None)
        if not conversation:
            return

        conversation.title = new_title
        conversation.updated_at = datetime.now()
        self._save_state_to_disk()

    def delete_conversation(self, conversation_id: str):
        """删除对话"""
        self._initialize_state()

        st.session_state.conversations = [item for item in st.session_state.conversations if item.session_id != conversation_id]
        st.session_state.contract_analysis_by_conversation.pop(conversation_id, None)
        st.session_state.uploaded_document_by_conversation.pop(conversation_id, None)
        st.session_state.show_contract_upload_by_conversation.pop(conversation_id, None)

        if st.session_state.current_conversation_id == conversation_id:
            st.session_state.current_conversation_id = st.session_state.conversations[0].session_id if st.session_state.conversations else None

        if not st.session_state.conversations:
            self.create_new_conversation()
        else:
            self._update_current_citations()
            st.session_state.contract_analysis = self.get_current_conversation_analysis()
            st.session_state.uploaded_document = self.get_current_uploaded_document()
            st.session_state.show_contract_upload = self.get_current_show_contract_upload()
            self._save_state_to_disk()

    def get_current_uploaded_document(self):
        """获取当前会话的上传文档"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            return None

        return st.session_state.uploaded_document_by_conversation.get(conversation.session_id)

    def set_current_uploaded_document(self, document):
        """设置当前会话的上传文档"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            st.session_state.uploaded_document = None
            return

        if document is None:
            st.session_state.uploaded_document_by_conversation.pop(conversation.session_id, None)
            st.session_state.show_doc_preview = False
        else:
            st.session_state.uploaded_document_by_conversation[conversation.session_id] = document

        st.session_state.uploaded_document = document
        self._save_state_to_disk()

    def clear_current_uploaded_document(self):
        """清除当前会话的上传文档"""
        self.set_current_uploaded_document(None)

    def get_current_show_contract_upload(self) -> bool:
        """获取当前会话是否显示上传面板"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            return False

        return bool(st.session_state.show_contract_upload_by_conversation.get(conversation.session_id, False))

    def set_current_show_contract_upload(self, show: bool):
        """设置当前会话是否显示上传面板"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            st.session_state.show_contract_upload = False
            return

        st.session_state.show_contract_upload_by_conversation[conversation.session_id] = bool(show)
        st.session_state.show_contract_upload = bool(show)
        self._save_state_to_disk()

    def get_current_conversation_analysis(self):
        """获取当前会话的合同分析结果"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            return None

        return st.session_state.contract_analysis_by_conversation.get(conversation.session_id)

    def set_current_conversation_analysis(self, analysis):
        """设置当前会话的合同分析结果"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            return

        st.session_state.contract_analysis_by_conversation[conversation.session_id] = analysis
        st.session_state.contract_analysis = analysis
        self._save_state_to_disk()

    def clear_current_conversation_analysis(self):
        """清除当前会话的合同分析结果"""
        self._initialize_state()
        conversation = self.get_current_conversation()
        if not conversation:
            st.session_state.contract_analysis = None
            return

        st.session_state.contract_analysis_by_conversation.pop(conversation.session_id, None)
        st.session_state.contract_analysis = None
        self._save_state_to_disk()

    def add_message(self, role: str, text: str, intent: str = None, citations: List[Citation] = None):
        """添加消息到当前对话"""
        self._initialize_state()

        conversation = self.get_current_conversation()
        if not conversation:
            conversation = self.create_new_conversation()

        message = Message(
            role=role,
            text=text,
            intent=intent,
            citations=citations or []
        )

        conversation.messages.append(message)
        conversation.updated_at = datetime.now()

        # 自动生成对话标题（取首条用户消息的前30个字符）
        if conversation.title == "新对话" and role == "user":
            conversation.title = text[:30] + ("..." if len(text) > 30 else "")

        # 更新引用列表
        self._update_current_citations()
        self._save_state_to_disk()

    def _update_current_citations(self):
        """更新当前对话的引用列表"""
        conversation = self.get_current_conversation()
        if not conversation:
            st.session_state.current_citations = []
            return

        all_citations = []
        for msg in conversation.messages:
            if msg.role == "assistant" and msg.citations:
                all_citations.extend(msg.citations)

        st.session_state.current_citations = all_citations


# 全局实例
session_manager = SessionManager()
