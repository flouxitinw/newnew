"""
layout_v2.py — 小律同学重设计版界面

设计方向：深色法律精英风格
- 主色：深墨 #0D1117，侧栏 #161B22
- 强调：金色 #C9A84C，冷白 #E6EDF3
- 去除 emoji 标题，改用细线分隔、精准排版
- 卡片感边框替代 Streamlit 默认控件堆叠
"""

import streamlit as st
from models.contract_analysis import CaseAnalysis, ContractAnalysis
from utils.session_manager import session_manager
from utils.config import config
from utils.document_parser import document_parser


# ─────────────────────────────────────────────
# 全局 CSS 注入
# ─────────────────────────────────────────────

_CSS = """
<style>
/* ── 全局字体 & 背景 ─────────────────────────── */
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;500;600&family=Inter:wght@300;400;500&display=swap');

html, body, [data-testid="stAppViewContainer"] {
    background-color: #0D1117 !important;
    color: #E6EDF3 !important;
    font-family: 'Inter', 'PingFang SC', 'Hiragino Sans GB', sans-serif;
}

/* ── 主容器 ─────────────────────────────────── */
[data-testid="stMainBlockContainer"] {
    padding: 0 !important;
    max-width: 100% !important;
    background: #0D1117;
}

/* ── 三栏容器 ────────────────────────────────── */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] {
    display: flex !important;
    flex-wrap: nowrap !important;
    height: 100vh !important;
    overflow: hidden !important;
    gap: 0 !important;
}

/* ── 所有列通用 ──────────────────────────────── */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"] {
    flex: 0 0 auto !important;
    min-width: 0 !important;
    overflow: hidden !important;
    height: 100vh !important;
}

[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {
    height: 100% !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
    scrollbar-width: thin;
    scrollbar-color: #30363D #161B22;
}

/* ── 左侧栏 ──────────────────────────────────── */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(1) {
    flex-basis: 17% !important;
}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(1) > div[data-testid="stVerticalBlock"] {
    background: #161B22;
    border-right: 1px solid #21262D;
    padding: 20px 14px;
}

/* ── 中间栏 ──────────────────────────────────── */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(2) {
    flex-basis: 63% !important;
}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(2) > div[data-testid="stVerticalBlock"] {
    background: #0D1117;
    padding: 28px 48px 16px;
}

/* ── 右侧栏 ──────────────────────────────────── */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(3) {
    flex-basis: 20% !important;
}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"]
> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]
> [data-testid="stColumn"]:nth-child(3) > div[data-testid="stVerticalBlock"] {
    background: #161B22;
    border-left: 1px solid #21262D;
    padding: 20px 14px;
}

/* ── 聊天消息 ────────────────────────────────── */
.stChatMessage {
    background: transparent !important;
    border: none !important;
    padding: 6px 0 !important;
}

[data-testid="stChatMessageContent"] {
    color: #E6EDF3 !important;
    font-size: 0.92rem;
    line-height: 1.7;
}

/* user 消息右对齐感 */
[data-testid="stChatMessage"][data-testid*="user"] {
    background: #1C2128 !important;
    border-radius: 8px !important;
    padding: 10px 14px !important;
}

/* ── 按钮全局重写 ────────────────────────────── */
.stButton > button {
    background: transparent !important;
    color: #8B949E !important;
    border: 1px solid #30363D !important;
    border-radius: 6px !important;
    font-size: 0.82rem !important;
    padding: 4px 10px !important;
    transition: all 0.15s ease !important;
    font-weight: 400 !important;
}
.stButton > button:hover {
    background: #21262D !important;
    color: #E6EDF3 !important;
    border-color: #C9A84C !important;
}

/* ── 主操作按钮（new conv）───────────────────── */
.primary-btn > button {
    background: #C9A84C !important;
    color: #0D1117 !important;
    border: none !important;
    font-weight: 600 !important;
    font-size: 0.84rem !important;
    letter-spacing: 0.03em;
}
.primary-btn > button:hover {
    background: #E0C06A !important;
    color: #0D1117 !important;
}

/* ── 对话项按钮 ──────────────────────────────── */
.conv-active {
    background: #1C2128;
    border-left: 2px solid #C9A84C;
    padding: 6px 10px;
    border-radius: 0 4px 4px 0;
    font-size: 0.83rem;
    color: #E6EDF3;
    margin-bottom: 2px;
}

.conv-item {
    padding: 6px 10px;
    border-radius: 4px;
    font-size: 0.83rem;
    color: #8B949E;
    margin-bottom: 2px;
}

/* ── 欢迎屏快捷按钮 ──────────────────────────── */
.quick-btn > button {
    background: #161B22 !important;
    border: 1px solid #30363D !important;
    color: #8B949E !important;
    font-size: 0.85rem !important;
    padding: 10px 16px !important;
    border-radius: 8px !important;
    text-align: left !important;
    width: 100% !important;
    transition: all 0.15s !important;
}
.quick-btn > button:hover {
    border-color: #C9A84C !important;
    color: #E6EDF3 !important;
    background: #1C2128 !important;
}

/* ── 分隔线 ──────────────────────────────────── */
hr {
    border-color: #21262D !important;
    margin: 10px 0 !important;
}

/* ── 标签文字 ────────────────────────────────── */
.label-gold {
    color: #C9A84C;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}

.section-title {
    color: #C9A84C;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    margin-bottom: 12px;
    display: block;
}

/* ── 右侧看板卡片 ────────────────────────────── */
.dash-card {
    background: #1C2128;
    border: 1px solid #21262D;
    border-radius: 8px;
    padding: 12px;
    margin-bottom: 10px;
}

.risk-high { border-left: 3px solid #F85149; padding-left: 10px; margin: 6px 0; }
.risk-mid  { border-left: 3px solid #D29922; padding-left: 10px; margin: 6px 0; }
.risk-low  { border-left: 3px solid #3FB950; padding-left: 10px; margin: 6px 0; }

/* ── 输入框 ──────────────────────────────────── */
.stChatInputContainer {
    background: #161B22 !important;
    border: 1px solid #30363D !important;
    border-radius: 10px !important;
}

/* ── Metric 组件 ─────────────────────────────── */
[data-testid="stMetric"] {
    background: #1C2128;
    border: 1px solid #21262D;
    border-radius: 8px;
    padding: 10px 12px;
}
[data-testid="stMetricLabel"] { color: #8B949E !important; font-size: 0.78rem !important; }
[data-testid="stMetricValue"] { color: #E6EDF3 !important; font-size: 1.4rem !important; }

/* ── Info/Success/Warning 框 ─────────────────── */
[data-testid="stAlert"] {
    background: #1C2128 !important;
    border: 1px solid #30363D !important;
    color: #8B949E !important;
    border-radius: 6px !important;
}

/* ── Expander ────────────────────────────────── */
details {
    background: #1C2128 !important;
    border: 1px solid #21262D !important;
    border-radius: 6px !important;
}
summary { color: #8B949E !important; font-size: 0.84rem !important; }

/* ── Progress bar ────────────────────────────── */
.stProgress > div > div > div {
    background: #C9A84C !important;
}

/* ── Caption ─────────────────────────────────── */
.stCaption { color: #6E7681 !important; font-size: 0.79rem !important; }

/* ── 隐藏 Streamlit 默认页眉 ─────────────────── */
#MainMenu, header, footer { visibility: hidden; }
</style>
"""


def _inject_css():
    st.markdown(_CSS, unsafe_allow_html=True)


def _section(label: str):
    st.markdown(f'<span class="section-title">{label}</span>', unsafe_allow_html=True)


class ThreeColumnLayoutV2:
    """重设计版三栏布局 — 深色法律精英风格"""

    def __init__(self):
        self.session_manager = session_manager
        self.config = config
        self.middle_container = None
        self.right_container = None

    def render(self):
        _inject_css()

        col_left, col_middle, col_right = st.columns([1, 3.5, 1])

        self.middle_container = col_middle
        self.right_container = col_right

        with col_left:
            self._render_sidebar()

        with col_middle:
            self._render_chat_area()

        with col_right:
            self._render_dashboard()

    def refresh_analysis_dashboard(self):
        if self.right_container is None:
            return
        with self.right_container:
            self._render_dashboard()

    # ─────────────────────────────────────────────
    # 左侧栏
    # ─────────────────────────────────────────────

    def _render_sidebar(self):
        # Logo & 品牌
        st.markdown(
            """
            <div style="margin-bottom:20px;">
              <div style="font-family:'Noto Serif SC',serif;font-size:1.15rem;
                          font-weight:600;color:#E6EDF3;letter-spacing:0.02em;">
                小律同学
              </div>
              <div style="font-size:0.72rem;color:#C9A84C;letter-spacing:0.12em;
                          text-transform:uppercase;margin-top:2px;">
                Legal AI Assistant
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 新建对话按钮
        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("+ 新建对话", use_container_width=True, key="v2_new_conv"):
            self.session_manager.create_new_conversation()
            st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("<hr>", unsafe_allow_html=True)

        # 已上传文档
        doc = self.session_manager.get_current_uploaded_document()
        if doc:
            _section("当前文档")
            fname = doc["filename"]
            if len(fname) > 18:
                fname = fname[:15] + "…"
            st.markdown(
                f'<div class="dash-card" style="font-size:0.82rem;color:#8B949E;">'
                f'<span style="color:#C9A84C;">▪</span> {fname}</div>',
                unsafe_allow_html=True,
            )
            c1, c2 = st.columns(2)
            with c1:
                if st.button("预览", key="v2_preview_doc", use_container_width=True):
                    st.session_state.show_doc_preview = not st.session_state.get("show_doc_preview", False)
            with c2:
                if st.button("清除", key="v2_clear_doc", use_container_width=True):
                    self.session_manager.clear_current_uploaded_document()
                    st.session_state.show_doc_preview = False
                    self.session_manager.clear_current_conversation_analysis()
                    st.rerun()

            if st.session_state.get("show_doc_preview", False):
                preview = doc["content"][:400] + ("…" if len(doc["content"]) > 400 else "")
                st.text_area("", preview, height=120, disabled=True,
                             label_visibility="collapsed", key="v2_doc_preview")

            st.markdown("<hr>", unsafe_allow_html=True)

        # 对话列表
        _section("对话历史")

        if "rename_conversation_id" not in st.session_state:
            st.session_state.rename_conversation_id = None
        if "delete_conversation_id" not in st.session_state:
            st.session_state.delete_conversation_id = None

        conversations = self.session_manager.get_all_conversations()
        current_id = st.session_state.current_conversation_id

        if not conversations:
            st.markdown('<span style="color:#6E7681;font-size:0.8rem;">暂无对话</span>', unsafe_allow_html=True)
            return

        for conv in conversations:
            is_current = conv.session_id == current_id
            title = conv.title[:14] + ("…" if len(conv.title) > 14 else "")

            if st.session_state.rename_conversation_id == conv.session_id:
                rk = f"v2_rename_{conv.session_id}"
                st.text_input("", key=rk, value=conv.title,
                              label_visibility="collapsed", placeholder="新名称")
                s, c = st.columns(2)
                with s:
                    if st.button("保存", key=f"v2_save_{conv.session_id}", use_container_width=True):
                        self.session_manager.rename_conversation(conv.session_id, st.session_state.get(rk, conv.title))
                        st.session_state.rename_conversation_id = None
                        st.rerun()
                with c:
                    if st.button("取消", key=f"v2_crn_{conv.session_id}", use_container_width=True):
                        st.session_state.rename_conversation_id = None
                        st.rerun()

            elif st.session_state.delete_conversation_id == conv.session_id:
                st.markdown('<span style="color:#F85149;font-size:0.79rem;">确认删除？</span>', unsafe_allow_html=True)
                s, c = st.columns(2)
                with s:
                    if st.button("确认", key=f"v2_cfmd_{conv.session_id}", use_container_width=True):
                        self.session_manager.delete_conversation(conv.session_id)
                        st.session_state.delete_conversation_id = None
                        st.rerun()
                with c:
                    if st.button("取消", key=f"v2_ccd_{conv.session_id}", use_container_width=True):
                        st.session_state.delete_conversation_id = None
                        st.rerun()

            else:
                t_col, r_col, d_col = st.columns([5.5, 0.9, 0.9])
                with t_col:
                    if is_current:
                        st.markdown(
                            f'<div class="conv-active">{title}</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        if st.button(title, key=f"v2_conv_{conv.session_id}",
                                     use_container_width=True):
                            self.session_manager.switch_conversation(conv.session_id)
                            st.rerun()
                with r_col:
                    if st.button("✎", key=f"v2_ren_{conv.session_id}",
                                 use_container_width=True, help="重命名"):
                        st.session_state.rename_conversation_id = conv.session_id
                        st.session_state.delete_conversation_id = None
                        st.rerun()
                with d_col:
                    if st.button("×", key=f"v2_del_{conv.session_id}",
                                 use_container_width=True, help="删除"):
                        st.session_state.delete_conversation_id = conv.session_id
                        st.session_state.rename_conversation_id = None
                        st.rerun()

    # ─────────────────────────────────────────────
    # 中间聊天区
    # ─────────────────────────────────────────────

    def _render_chat_area(self):
        conversation = self.session_manager.get_current_conversation()
        has_messages = conversation and len(conversation.messages) > 0

        if self.session_manager.get_current_show_contract_upload():
            self._render_contract_upload_panel()

        if not has_messages:
            self._render_welcome_screen()
        else:
            for idx, msg in enumerate(conversation.messages):
                with st.chat_message(msg.role):
                    st.markdown(msg.text)

                    if msg.role == "assistant" and msg.intent == "doc_gen" and len(msg.text) > 100:
                        from utils.document_generator import document_generator
                        from datetime import datetime
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        doc_bytes = document_generator.generate_legal_document(
                            content=msg.text, title="法律文书")
                        st.download_button(
                            label="下载 Word 文档",
                            data=doc_bytes,
                            file_name=f"法律文书_{ts}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True,
                            key=f"v2_dl_{idx}",
                        )

    def _render_welcome_screen(self):
        st.markdown(
            """
            <div style="padding: 60px 0 32px; text-align: center;">
              <div style="font-family:'Noto Serif SC',serif;font-size:1.9rem;
                          font-weight:600;color:#E6EDF3;letter-spacing:0.02em;
                          margin-bottom:6px;">
                小律同学
              </div>
              <div style="color:#C9A84C;font-size:0.78rem;letter-spacing:0.15em;
                          text-transform:uppercase;margin-bottom:32px;">
                AI Legal Assistant
              </div>
              <div style="color:#6E7681;font-size:0.88rem;max-width:360px;
                          margin:0 auto 40px;">
                专业法律检索 · 合同审查 · 文书生成
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2 = st.columns(2)

        quick_items = [
            ("法规检索", "帮我查询民法典第 1087 条的内容", "btn_v2_statute"),
            ("案例检索", "检索深圳关于婚内财产协议的案例", "btn_v2_case"),
            ("文书生成", "帮我生成一份合伙协议草案", "btn_v2_docgen"),
            ("合同审查", None, "btn_v2_review"),
            ("法律研究", "我想深度研究居住权的法律适用问题", "btn_v2_research"),
        ]

        for i, (label, pre_input, key) in enumerate(quick_items):
            col = col1 if i % 2 == 0 else col2
            with col:
                st.markdown('<div class="quick-btn">', unsafe_allow_html=True)
                if st.button(label, key=key, use_container_width=True):
                    if pre_input:
                        st.session_state.pre_input = pre_input
                    else:
                        self.session_manager.set_current_show_contract_upload(True)
                        st.session_state.pre_input = None
                    st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

    def _render_contract_upload_panel(self):
        _, col_c, _ = st.columns([1, 2, 1])
        with col_c:
            st.markdown(
                '<div class="dash-card">',
                unsafe_allow_html=True,
            )
            _section("上传合同文件")
            uploaded_file = st.file_uploader(
                "支持 PDF / DOCX / DOC",
                type=["pdf", "docx", "doc"],
                key="v2_contract_upload",
                label_visibility="collapsed",
            )
            if st.button("取消", key="v2_cancel_upload", use_container_width=True):
                self.session_manager.set_current_show_contract_upload(False)
                st.session_state.pop("v2_contract_upload", None)
                st.rerun()

            if uploaded_file:
                try:
                    ft = uploaded_file.name.split(".")[-1].lower()
                    extracted = document_parser.parse_file(uploaded_file.getvalue(), ft)
                    self.session_manager.set_current_uploaded_document({
                        "filename": uploaded_file.name,
                        "content": extracted,
                        "type": ft,
                    })
                    st.session_state.pop("v2_contract_upload", None)
                    self.session_manager.set_current_show_contract_upload(False)
                    st.session_state.pre_input = "请帮我审查这份合同，指出主要风险并给出修改建议。"
                    st.rerun()
                except Exception as e:
                    st.error(f"解析失败：{e}")
            st.markdown('</div>', unsafe_allow_html=True)

    # ─────────────────────────────────────────────
    # 右侧看板
    # ─────────────────────────────────────────────

    def _render_dashboard(self):
        analysis = self.session_manager.get_current_conversation_analysis()
        doc = self.session_manager.get_current_uploaded_document()

        _section("分析看板")

        if not analysis:
            if doc:
                fname = doc["filename"][:20]
                st.markdown(
                    f'<div class="dash-card" style="font-size:0.82rem;color:#8B949E;">'
                    f'<span style="color:#C9A84C;">▪</span> {fname}<br>'
                    f'<span style="font-size:0.75rem;">文档已就绪，请提问分析需求</span></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    '<div class="dash-card" style="font-size:0.8rem;color:#6E7681;">'
                    '上传文件或开始对话后<br>此处将显示结构化分析</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    '<div style="margin-top:16px;">'
                    '<div style="color:#6E7681;font-size:0.75rem;line-height:1.9;">'
                    '合同审查 → 评分 · 风险 · 合规<br>'
                    '案例分析 → 事实 · 焦点 · 裁判'
                    '</div></div>',
                    unsafe_allow_html=True,
                )
            return

        if isinstance(analysis, ContractAnalysis):
            self._render_contract_analysis(analysis)
        elif isinstance(analysis, CaseAnalysis):
            self._render_case_analysis(analysis)

    def _render_contract_analysis(self, analysis: ContractAnalysis):
        score = analysis.overall_score
        if score >= 80:
            score_color, label = "#3FB950", "低风险"
        elif score >= 60:
            score_color, label = "#D29922", "中等风险"
        else:
            score_color, label = "#F85149", "高风险"

        st.markdown(
            f'<div class="dash-card" style="text-align:center;">'
            f'<div style="font-size:2rem;font-weight:700;color:{score_color};">{score}</div>'
            f'<div style="font-size:0.72rem;color:#8B949E;margin-top:2px;">综合评分 · {label}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        if analysis.summary:
            st.markdown(
                f'<div style="font-size:0.79rem;color:#8B949E;margin:6px 0 12px;">'
                f'{analysis.summary}</div>',
                unsafe_allow_html=True,
            )

        # 风险分布
        if analysis.risks:
            _section("风险识别")
            risk_counts = {"high": 0, "medium": 0, "low": 0}
            for r in analysis.risks:
                risk_counts[r.level] += 1

            c1, c2, c3 = st.columns(3)
            for col, (lv, cnt, color, lbl) in zip(
                [c1, c2, c3],
                [("high", risk_counts["high"], "#F85149", "高"),
                 ("medium", risk_counts["medium"], "#D29922", "中"),
                 ("low", risk_counts["low"], "#3FB950", "低")],
            ):
                with col:
                    st.markdown(
                        f'<div style="text-align:center;background:#1C2128;border:1px solid #21262D;'
                        f'border-radius:6px;padding:8px 4px;">'
                        f'<div style="font-size:1.2rem;font-weight:600;color:{color};">{cnt}</div>'
                        f'<div style="font-size:0.68rem;color:#6E7681;">{lbl}风险</div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )

            st.markdown("<br>", unsafe_allow_html=True)
            for risk in analysis.risks:
                cls = {"high": "risk-high", "medium": "risk-mid", "low": "risk-low"}.get(risk.level, "risk-low")
                st.markdown(
                    f'<div class="{cls}">'
                    f'<div style="font-size:0.82rem;color:#E6EDF3;font-weight:500;">{risk.title}</div>'
                    f'<div style="font-size:0.76rem;color:#8B949E;margin-top:2px;">{risk.description[:80]}…</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        # 合规进度
        if analysis.compliance_items:
            _section("合规检查")
            total = len(analysis.compliance_items)
            ok = sum(1 for x in analysis.compliance_items if x.status)
            st.progress(ok / total if total else 0, text=f"{ok}/{total} 项合规")

        # 关键要素
        if analysis.key_entities:
            _section("关键要素")
            for e in analysis.key_entities[:6]:
                st.markdown(
                    f'<div style="font-size:0.79rem;color:#8B949E;margin:3px 0;">'
                    f'<span style="color:#C9A84C;">{e.label}</span>  {e.value}</div>',
                    unsafe_allow_html=True,
                )

        # 法律依据
        if analysis.legal_bases:
            _section("法律依据")
            for b in analysis.legal_bases:
                with st.expander(f"{b.law_name} {b.article}", expanded=False):
                    st.caption(b.relevance)
                    st.markdown(
                        f'<div style="font-size:0.78rem;color:#8B949E;">{b.content[:200]}</div>',
                        unsafe_allow_html=True,
                    )

    def _render_case_analysis(self, analysis: CaseAnalysis):
        if analysis.case_title:
            st.markdown(
                f'<div style="font-size:0.9rem;font-weight:600;color:#E6EDF3;'
                f'margin-bottom:8px;">{analysis.case_title}</div>',
                unsafe_allow_html=True,
            )

        if analysis.summary:
            st.markdown(
                f'<div class="dash-card" style="font-size:0.79rem;color:#8B949E;">'
                f'{analysis.summary[:200]}</div>',
                unsafe_allow_html=True,
            )

        if analysis.fact_summary:
            _section("事实摘要")
            for i, item in enumerate(analysis.fact_summary[:3], 1):
                st.markdown(
                    f'<div style="font-size:0.79rem;color:#8B949E;margin:4px 0;">'
                    f'<span style="color:#C9A84C;">{i}.</span> {item.content[:100]}</div>',
                    unsafe_allow_html=True,
                )

        if analysis.dispute_focus:
            _section("争议焦点")
            for i, item in enumerate(analysis.dispute_focus, 1):
                st.markdown(
                    f'<div style="font-size:0.79rem;color:#8B949E;margin:4px 0;">'
                    f'<span style="color:#C9A84C;">{i}.</span> {item.content[:100]}</div>',
                    unsafe_allow_html=True,
                )

        if analysis.legal_articles:
            _section("相关法条")
            for item in analysis.legal_articles:
                with st.expander(item.article, expanded=False):
                    st.caption(item.reason[:120])

        if analysis.conclusion:
            _section("结论")
            st.markdown(
                f'<div class="dash-card" style="font-size:0.82rem;color:#3FB950;">'
                f'{analysis.conclusion[:200]}</div>',
                unsafe_allow_html=True,
            )


layout_manager_v2 = ThreeColumnLayoutV2()
