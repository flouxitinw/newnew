import os
import streamlit as st
from datetime import datetime

from models.data_models import APIResponse
from utils.document_generator import document_generator
from utils.document_parser import document_parser
from utils.session_manager import session_manager

# UI_VERSION=v2 → 新版深色界面；其他 → 原版
if os.environ.get("UI_VERSION", "v2") == "v2":
    from ui.layout_v2 import layout_manager_v2 as layout_manager
else:
    from ui.layout import layout_manager

# ==========================================
# 页面配置
# ==========================================
st.set_page_config(
    page_title="小律同学",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ==========================================
# 自定义 CSS
# ==========================================
st.markdown(
    """
<style>
    /* 主容器 - 限制总宽度并防止内容溢出 */
    [data-testid="stMainBlockContainer"] {
        padding: 24px 0 0 0;
        max-width: 100%;
    }

    /* 仅命中顶层三栏容器，避免影响内部嵌套 columns */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-wrap: nowrap !important;
        align-items: stretch !important;
        width: 100% !important;
        overflow-x: hidden !important;
    }

    /* 顶层列容器尺寸固定 */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {
        flex: 0 0 auto !important;
        min-width: 0 !important;
        overflow: hidden !important;
        height: calc(100vh - 100px) !important;
    }

    /* 每栏内部容器独立滚动，互不影响 */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {
        height: 100% !important;
        overflow-y: scroll !important;
        overflow-x: hidden !important;
        scrollbar-gutter: stable;
        overscroll-behavior: contain;
        scrollbar-width: auto;
        scrollbar-color: #8f99a8 #e6ebf0;
    }

    /* WebKit 滚动条样式（Chrome/Edge） */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > div[data-testid="stVerticalBlock"]::-webkit-scrollbar {
        width: 14px;
    }

    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > div[data-testid="stVerticalBlock"]::-webkit-scrollbar-track {
        background: #e6ebf0;
        border-left: 1px solid #d3dae2;
    }

    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > div[data-testid="stVerticalBlock"]::-webkit-scrollbar-thumb {
        background: #8f99a8;
        border: 3px solid #e6ebf0;
        border-radius: 8px;
        min-height: 48px;
    }

    /* 左侧栏（对话历史）- 比例 1 */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) {
        flex-basis: calc(100% / 5.5) !important;
    }

    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(1) > div[data-testid="stVerticalBlock"] {
        background-color: #f8f9fa;
        border-right: 1px solid #eef0f2;
        padding: 12px;
    }

    /* 中间栏（对话区域）- 比例 3.5 */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) {
        flex-basis: calc(100% * 3.5 / 5.5) !important;
    }

    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(2) > div[data-testid="stVerticalBlock"] {
        background-color: #ffffff;
        padding: 16px;
        word-break: break-word;
        overflow-wrap: break-word;
    }

    /* 右侧栏（分析看板）- 比例 1 */
    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) {
        flex-basis: calc(100% / 5.5) !important;
    }

    [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:nth-child(3) > div[data-testid="stVerticalBlock"] {
        background-color: #f8f9fa;
        border-left: 1px solid #eef0f2;
        padding: 12px;
    }

    /* 防止列内容元素超出列宽 */
    [data-testid="column"] > * {
        max-width: 100% !important;
        word-break: break-word !important;
        overflow-wrap: break-word !important;
    }

    /* Markdown 文本防止溢出 */
    [data-testid="column"] .markdown-text-container {
        word-break: break-word !important;
        overflow-wrap: break-word !important;
        max-width: 100% !important;
    }

    /* 代码块防止溢出 */
    [data-testid="column"] code {
        word-break: break-word !important;
        overflow-wrap: break-word !important;
    }

    /* 聊天消息样式 */
    .stChatMessage {
        padding: 8px;
        margin: 6px 0;
        border-radius: 6px;
        width: 100%;
        word-break: break-word;
    }

    /* 标题样式优化 */
    h3 {
        font-size: 1.2rem;
        margin-bottom: 1rem;
    }

    /* 按钮样式优化 */
    .stButton > button {
        border-radius: 6px;
    }

    /* 表格防止溢出 */
    table {
        max-width: 100% !important;
        word-break: break-word !important;
    }
</style>
""",
    unsafe_allow_html=True,
)


# ==========================================
# 主函数
# ==========================================
def main():
    """主函数"""

    if not session_manager.get_current_conversation():
        session_manager.create_new_conversation()

    if "uploaded_document" not in st.session_state:
        st.session_state.uploaded_document = None

    if "show_contract_upload" not in st.session_state:
        st.session_state.show_contract_upload = False

    if "contract_analysis" not in st.session_state:
        st.session_state.contract_analysis = None

    st.session_state.uploaded_document = session_manager.get_current_uploaded_document()
    st.session_state.show_contract_upload = session_manager.get_current_show_contract_upload()
    st.session_state.contract_analysis = session_manager.get_current_conversation_analysis()

    layout_manager.render()
    handle_user_input()


def _parse_chat_submission(submission):
    """拆分聊天输入与附件。"""

    if submission is None:
        return None, []

    if hasattr(submission, "text") and hasattr(submission, "files"):
        return submission.text or "", list(submission.files or [])

    if isinstance(submission, dict):
        return submission.get("text", "") or "", list(submission.get("files", []) or [])

    return submission, []


def _store_uploaded_document(uploaded_file):
    """解析并保存上传的文档。"""

    file_type = uploaded_file.name.split(".")[-1].lower()
    file_bytes = uploaded_file.getvalue()
    extracted_text = document_parser.parse_file(file_bytes, file_type)

    session_manager.set_current_uploaded_document({
        "filename": uploaded_file.name,
        "content": extracted_text,
        "type": file_type,
    })




def _run_agent_mode(user_input: str) -> APIResponse:
    """Agent 模式：通过 LangGraph ReAct + Reflexion 图处理用户请求。"""
    from langchain_core.messages import HumanMessage, SystemMessage
    from agents.graph import agent_graph
    from memory.episodic import episodic_memory

    thread_id = (
        st.session_state.get("current_conversation_id")
        or st.session_state.get("user_id", "default")
    )

    doc_info = session_manager.get_current_uploaded_document()
    if doc_info:
        full_input = (
            f"[已上传文档：{doc_info['filename']}]\n\n"
            f"{doc_info['content']}\n\n---\n用户问题：{user_input}"
        )
    else:
        full_input = user_input

    # 检索情节记忆中的相似历史经验，注入系统提示
    similar_episodes = episodic_memory.search_similar(user_input, top_k=2)
    episodic_context = episodic_memory.format_for_context(similar_episodes)

    system_prompt = (
        "你是小律同学，一位资深法律顾问助理，具备5年以上法律实务经验，覆盖合同审查、文书起草、"
        "案例检索、合规检查、法律研究等全场景法律服务。\n\n"
        "## 工具使用规则（严格遵守）\n"
        "1. 用户询问法律条文、法规内容、法条编号 → 必须先调用 search_laws 检索；\n"
        "2. 用户询问案例、判决、裁判文书、类案 → 必须先调用 search_cases 检索；\n"
        "3. 需要某条法规/案例的完整内容 → 调用 get_law_detail 或 get_case_detail；\n"
        "4. legal_research 仅用于在已获得真实检索数据后做深度分析，不可替代检索工具直接回答；\n"
        "5. 合同审查 → review_contract；案例分析 → analyze_case；文书生成 → generate_document。\n\n"
        "## 核心工作规范\n"
        "- 禁止凭空编造法条编号或案号，所有法律数据必须来自工具返回结果；\n"
        "- 引用法律条文须标注具体条款（如《民法典》第X条第Y款），不可笼统提及；\n"
        "- 避免使用模糊表述（如\"尽快\"\"合理\"\"适当\"），义务条款须明确时间节点和量化标准；\n"
        "- 输出优先采用结构化格式（表格、分点列举、标题分段），便于客户阅读和执行；\n"
        "- 涉及法律风险分析时，按高/中/低三级标注风险等级，并给出应对建议。\n\n"
        "## 场景化工作指引\n"
        "【合同审查】：识别风险条款（付款条件、违约责任、争议解决、知识产权），逐条标注风险等级，"
        "对比原文与修改建议，引用《民法典》及相关司法解释支撑分析。\n"
        "【文书起草】：先生成完整文书初稿（起诉状、律师函、法律意见书、申请书等），"
        "再附\"材料补充清单\"提示用户缺失的必要信息，确保格式符合法院/行政机关规范。\n"
        "【案例检索】：优先提供近3年最高院/高院指导性案例，提取裁判要旨和胜诉关键因素，"
        "对比类案差异点并标注对本案的影响程度。\n"
        "【合规检查】：按主体/条款/履行/争议解决四维度审查，标注违法强制性规定的条款，"
        "提供整改方案（短期/中期/长期）和责任人建议。\n"
        "【法律研究】：检索法条原文及司法解释，标注法律冲突条款及适用优先级，"
        "结合类案裁判倾向给出明确法律适用结论。"
    )
    if episodic_context:
        system_prompt += f"\n\n{episodic_context}"

    invoke_input = {
        "messages": [
            SystemMessage(content=system_prompt),
            HumanMessage(content=full_input),
        ],
        "plan": [],
        "tool_results": [],
        "reflection": {},
        "quality_score": 1.0,
        "final_response": "",
        "retry_count": 0,
        "reasoning_trace": [],
    }

    with st.status("🤖 Agent 正在推理中...", expanded=False) as status:
        try:
            result = agent_graph.invoke(
                invoke_input,
                config={"configurable": {"thread_id": thread_id}},
            )
        except Exception as e:
            status.update(label="❌ Agent 执行失败", state="error")
            return APIResponse(
                success=False,
                content="",
                error_message=f"Agent 执行失败: {e}",
            )

        tool_count = len(result.get("tool_results") or [])
        quality = result.get("quality_score", 1.0)
        retry_count = result.get("retry_count", 0)

        parts = [f"质量 {quality:.0%}", f"工具调用 {tool_count} 次"]
        if retry_count > 0:
            parts.append(f"重试 {retry_count} 次")
        status.update(
            label=f"✅ 推理完成（{'，'.join(parts)}）",
            state="complete",
        )

        _TOOL_LABELS = {
            "search_laws": "检索法规",
            "search_cases": "检索案例",
            "get_law_detail": "获取法规全文",
            "get_case_detail": "获取案例全文",
            "legal_research": "深度法律研究",
            "review_contract": "合同审查",
            "analyze_case": "案例分析",
            "generate_document": "文书生成",
        }
        trace = result.get("reasoning_trace") or []
        for step in trace:
            if step.get("thought"):
                st.markdown(f"💭 **思考：** {step['thought']}")
            tool_label = _TOOL_LABELS.get(step.get("action", ""), step.get("action", ""))
            st.markdown(f"🔧 **工具：** `{tool_label}`")
            args = step.get("args", {})
            key_arg = (
                args.get("query") or args.get("keyword") or
                args.get("case_id") or args.get("law_id") or
                args.get("question") or ""
            )
            if key_arg:
                st.caption(f"↳ {key_arg}")
            if step.get("observation"):
                st.caption(f"📊 {step['observation'][:150]}")

    final_text = result.get("final_response", "")
    if final_text:
        st.markdown(final_text)
        # 将本次交互存入情节记忆，供后续会话检索
        episodic_memory.add_episode(
            query=user_input,
            response=final_text,
            quality_score=result.get("quality_score", 1.0),
        )

    return APIResponse(success=True, content=final_text, citations=[])


def handle_user_input():
    """处理用户输入：始终走 Agent 流程。"""

    user_input = st.session_state.pop("pre_input", None)

    if not user_input:
        middle_col = getattr(layout_manager, "middle_container", None)
        if middle_col is not None:
            submission = middle_col.chat_input(
                "在此描述您的需求...",
                accept_file=True,
                file_type=["pdf", "docx", "doc"],
                key="chat_input",
            )
        else:
            submission = st.chat_input(
                "在此描述您的需求...",
                accept_file=True,
                file_type=["pdf", "docx", "doc"],
                key="chat_input",
            )

        if submission is None:
            return

        user_input, uploaded_files = _parse_chat_submission(submission)

        if uploaded_files:
            try:
                _store_uploaded_document(uploaded_files[0])
            except Exception as e:
                st.error(f"文件解析失败: {str(e)}")
                return
            if not user_input.strip():
                st.rerun()

    if not user_input:
        return

    session_manager.add_message("user", user_input)

    middle_col = getattr(layout_manager, "middle_container", None)

    def _render():
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.chat_message("assistant"):
            response = _run_agent_mode(user_input)
            if response.success:
                _maybe_offer_download(user_input, response.content)
                session_manager.add_message("assistant", response.content, intent="agent")
                conv = session_manager.get_current_conversation()
                msg_key = f"{conv.session_id}_{len(conv.messages)}" if conv else "resp"
                _show_feedback(user_input, response.content, msg_key)
            else:
                st.error(f"❌ {response.error_message}")
                session_manager.add_message("assistant", f"❌ {response.error_message}", intent="agent")

    if middle_col is not None:
        with middle_col:
            _render()
    else:
        _render()


def _remove_last_exchange():
    """删除当前对话最后一轮的 user + assistant 消息，供重新生成使用。"""
    conv = session_manager.get_current_conversation()
    if not conv:
        return
    msgs = conv.messages
    if msgs and msgs[-1].role == "assistant":
        msgs.pop()
    if msgs and msgs[-1].role == "user":
        msgs.pop()
    session_manager._save_state_to_disk()


def _show_feedback(user_input: str, content: str, msg_key: str):
    """在回复下方显示满意度反馈按钮和重新生成按钮。"""
    from memory.episodic import episodic_memory

    fb_key = f"fb_{msg_key}"

    if st.session_state.get(fb_key):
        fb = st.session_state[fb_key]
        if fb == "like":
            st.caption("✅ 已标记为满意，感谢反馈")
        else:
            st.caption("📝 已记录，将用于优化后续回答")
        return

    st.divider()
    col1, col2, col3, _ = st.columns([1, 1, 2, 4])
    with col1:
        if st.button("👍", key=f"like_{msg_key}", help="满意"):
            episodic_memory.add_episode(user_input, content, quality_score=1.0)
            st.session_state[fb_key] = "like"
            st.rerun()
    with col2:
        if st.button("👎", key=f"dislike_{msg_key}", help="不满意"):
            episodic_memory.add_episode(user_input, content, quality_score=0.1)
            st.session_state[fb_key] = "dislike"
            st.rerun()
    with col3:
        if st.button("🔄 重新生成", key=f"regen_{msg_key}"):
            _remove_last_exchange()
            st.session_state.pre_input = user_input
            st.rerun()


def _maybe_offer_download(user_input: str, content: str):
    """如果是文书生成类请求且内容足够长，提供 Word 下载。"""
    doc_keywords = ["生成", "起草", "写一份", "帮我写", "文书", "合同模板", "协议模板", "起诉状", "申请书", "协议书"]
    if len(content) > 200 and any(k in user_input for k in doc_keywords):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        doc_bytes = document_generator.generate_legal_document(content=content, title="法律文书")
        st.divider()
        st.download_button(
            label="📥 下载为 Word 文档",
            data=doc_bytes,
            file_name=f"法律文书_{timestamp}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
            key=f"download_{timestamp}",
        )
        st.caption("💡 提示：点击上方按钮即可下载 Word 格式文档")


if __name__ == "__main__":
    main()
