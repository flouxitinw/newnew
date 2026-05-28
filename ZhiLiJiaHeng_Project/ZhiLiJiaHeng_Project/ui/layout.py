import streamlit as st
from models.contract_analysis import CaseAnalysis, ContractAnalysis
from utils.session_manager import session_manager
from utils.config import config
from utils.document_parser import document_parser


class ThreeColumnLayout:
    """三栏布局管理器"""

    def __init__(self):
        self.session_manager = session_manager
        self.config = config
        self.middle_container = None
        self.right_container = None

    def render(self):
        """
        渲染三栏布局

        布局结构：
        - 左侧栏：对话历史列表（可滚动）
        - 中间栏：当前对话区域（可滚动）
        - 右侧栏：文档分析看板（可滚动）
        """

        # 调整列宽：两侧较窄，中间显著更宽
        col_left, col_middle, col_right = st.columns([1, 3.5, 1])

        # 保存中间容器引用，供外部（例如 app.py）在中间列渲染输入框
        self.middle_container = col_middle
        self.right_container = col_right

        with col_left:
            self._render_conversation_history()

        with col_middle:
            self._render_chat_area()

        with col_right:
            self._render_analysis_dashboard()

    def refresh_analysis_dashboard(self):
        """在当前运行轮次内刷新右侧看板。"""
        if self.right_container is None:
            return

        with self.right_container:
            self._render_analysis_dashboard()

    def _render_conversation_history(self):
        """渲染左侧对话历史列表（压缩版）"""
        st.markdown("### 📚 对话")

        if "rename_conversation_id" not in st.session_state:
            st.session_state.rename_conversation_id = None

        if "delete_conversation_id" not in st.session_state:
            st.session_state.delete_conversation_id = None

        if st.button("➕ 新建", use_container_width=True):
            self.session_manager.create_new_conversation()
            st.rerun()

        st.divider()

        current_document = self.session_manager.get_current_uploaded_document()
        if current_document:
            doc_info = current_document
            st.markdown("### 📎 文档")

            filename = doc_info["filename"]
            if len(filename) > 15:
                filename = filename[:12] + "..."

            st.info(f"📄 {filename}")

            col1, col2 = st.columns(2)
            with col1:
                if st.button("👁️", use_container_width=True, key="preview_doc", help="预览文档"):
                    st.session_state.show_doc_preview = True
            with col2:
                if st.button("🗑️", use_container_width=True, key="clear_doc", help="清除文档"):
                    self.session_manager.clear_current_uploaded_document()
                    st.session_state.show_doc_preview = False
                    self.session_manager.clear_current_conversation_analysis()
                    st.rerun()

            if st.session_state.get("show_doc_preview", False):
                with st.expander("📄 文档内容", expanded=True):
                    preview_text = doc_info["content"][:500]
                    if len(doc_info["content"]) > 500:
                        preview_text += "..."
                    st.text_area("", preview_text, height=150, disabled=True, label_visibility="collapsed")
                    if st.button("关闭"):
                        st.session_state.show_doc_preview = False
                        st.rerun()

            st.divider()

        conversations = self.session_manager.get_all_conversations()
        current_id = st.session_state.current_conversation_id

        if not conversations:
            st.caption("暂无对话")
            return

        # 显示所有对话（左侧栏可滚动）
        for conv in conversations:
            is_current = conv.session_id == current_id
            title = conv.title
            if len(title) > 12:
                title = title[:10] + "..."

            if st.session_state.rename_conversation_id == conv.session_id:
                rename_key = f"rename_title_{conv.session_id}"
                if rename_key not in st.session_state:
                    st.session_state[rename_key] = conv.title

                st.text_input(
                    "重命名对话",
                    key=rename_key,
                    label_visibility="collapsed",
                    placeholder="输入新名称",
                )

                save_col, cancel_col = st.columns(2)
                with save_col:
                    if st.button("保存", use_container_width=True, key=f"save_rename_{conv.session_id}"):
                        self.session_manager.rename_conversation(conv.session_id, st.session_state.get(rename_key, conv.title))
                        st.session_state.rename_conversation_id = None
                        st.rerun()
                with cancel_col:
                    if st.button("取消", use_container_width=True, key=f"cancel_rename_{conv.session_id}"):
                        st.session_state.rename_conversation_id = None
                        st.rerun()

            elif st.session_state.delete_conversation_id == conv.session_id:
                st.warning("确认删除此对话？")
                confirm_col, cancel_col = st.columns(2)
                with confirm_col:
                    if st.button("确认", use_container_width=True, key=f"confirm_delete_{conv.session_id}"):
                        self.session_manager.delete_conversation(conv.session_id)
                        st.session_state.delete_conversation_id = None
                        st.rerun()
                with cancel_col:
                    if st.button("取消", use_container_width=True, key=f"cancel_delete_{conv.session_id}"):
                        st.session_state.delete_conversation_id = None
                        st.rerun()

            else:
                title_col, rename_col, delete_col = st.columns([5.6, 0.8, 0.8])
                with title_col:
                    if is_current:
                        st.markdown(f"**🔹 {title}**")
                    else:
                        if st.button(title, key=f"conv_{conv.session_id}", use_container_width=True):
                            self.session_manager.switch_conversation(conv.session_id)
                            st.rerun()

                with rename_col:
                    if st.button("✏️", key=f"rename_btn_{conv.session_id}", use_container_width=True, help="重命名对话"):
                        st.session_state.rename_conversation_id = conv.session_id
                        st.session_state.delete_conversation_id = None
                        st.rerun()

                with delete_col:
                    if st.button("🗑️", key=f"delete_btn_{conv.session_id}", use_container_width=True, help="删除对话"):
                        st.session_state.delete_conversation_id = conv.session_id
                        st.session_state.rename_conversation_id = None
                        st.rerun()

            st.divider()

    def _render_chat_area(self):
        """渲染中间聊天区域"""
        conversation = self.session_manager.get_current_conversation()
        has_messages = conversation and len(conversation.messages) > 0

        # 只在没有对话时显示标题
        if not has_messages:
            st.markdown("### ⚖️ 小律同学法律智能助手")

        if self.session_manager.get_current_show_contract_upload():
            self._render_contract_upload_panel()

        # 没有对话时显示欢迎屏幕，有对话后就不显示
        if not has_messages:
            self._render_welcome_screen()
        else:
            # 有对话时显示消息历史
            for idx, msg in enumerate(conversation.messages):
                with st.chat_message(msg.role):
                    st.markdown(msg.text)

                    if msg.role == "assistant" and msg.intent == "doc_gen" and len(msg.text) > 100:
                        st.divider()

                        from utils.document_generator import document_generator
                        from datetime import datetime

                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"法律文书_{timestamp}.docx"

                        doc_bytes = document_generator.generate_legal_document(
                            content=msg.text,
                            title="法律文书"
                        )

                        st.download_button(
                            label="📥 下载为 Word 文档",
                            data=doc_bytes,
                            file_name=filename,
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                            use_container_width=True,
                            key=f"download_history_{idx}"
                        )

                    if msg.intent and msg.role == "assistant":
                        intent_name = self.config.intent_labels.get(msg.intent, msg.intent)
                        st.caption(f"🎯 意图：{intent_name}")

    def _render_welcome_screen(self):
        """渲染欢迎屏幕（功能卡片）"""
        st.markdown("#### 👋 欢迎使用小律同学法律智能助手")
        st.caption("请选择一个功能开始，或直接输入您的问题：")

        st.markdown("")  # 添加一点空白

        # 单列显示，更紧凑
        if st.button("📜 法规检索", use_container_width=True, key="btn_statute"):
            st.session_state.pre_input = "帮我查询民法典第 1087 条的内容"
            st.rerun()

        if st.button("🔍 案例检索", use_container_width=True, key="btn_case"):
            st.session_state.pre_input = "检索深圳关于婚内财产协议的案例"
            st.rerun()

        if st.button("📝 文书生成", use_container_width=True, key="btn_doc_gen"):
            st.session_state.pre_input = "帮我生成一份合伙协议草案"
            st.rerun()

        if st.button("🛡️ 合同审查", use_container_width=True, key="btn_review"):
            self.session_manager.set_current_show_contract_upload(True)
            st.session_state.pre_input = None
            st.rerun()

        if st.button("🎓 法律研究", use_container_width=True, key="btn_research"):
            st.session_state.pre_input = "我想深度研究居住权的法律适用问题"
            st.rerun()

    def _render_analysis_dashboard(self):
        """渲染右侧文档分析看板"""
        analysis = self.session_manager.get_current_conversation_analysis()

        if not analysis:
            # 没有分析数据时显示引导信息
            st.markdown("### 📊 文档分析看板")
            uploaded_document = self.session_manager.get_current_uploaded_document()

            st.markdown("#### 🧭 当前会话工作台")
            st.caption("这里只显示本次对话里的文档/案例分析结果。切换会话后，这里的内容也会跟着切换。")

            if uploaded_document:
                filename = uploaded_document["filename"]
                if len(filename) > 18:
                    filename = filename[:15] + "..."

                st.info(f"📎 已上传文档：{filename}")
                st.caption("下一步：提问分析需求，右侧将显示结构化分析")
            else:
                st.info("📌 还没有上传文档。上传后，这里会自动显示结构化分析。")
                st.caption("你也可以直接在中间栏提问，右侧会保持空态提示，不会串到别的会话。")

            st.markdown("---")
            st.caption("📋 **合同审查**：评分、风险、合规")
            st.caption("⚖️ **案例分析**：事实、焦点、裁判")
            return

        # 根据分析类型渲染不同内容
        if isinstance(analysis, ContractAnalysis):
            st.markdown("### 📊 合同分析看板")
            self._render_contract_analysis(analysis)
        elif isinstance(analysis, CaseAnalysis):
            st.markdown("### ⚖️ 案例分析看板")
            self._render_case_analysis(analysis)

    def _render_contract_analysis(self, analysis: ContractAnalysis):
        """渲染合同分析结果"""
        self._render_score_card(analysis)
        st.divider()
        self._render_key_entities(analysis)
        st.divider()
        self._render_risk_profile(analysis)
        st.divider()
        self._render_compliance_checklist(analysis)
        st.divider()
        self._render_legal_basis(analysis)

    def _render_score_card(self, analysis):
        """渲染综合评分卡片"""
        score = analysis.overall_score

        if score >= 80:
            emoji = "✅"
            label = "风险较低"
        elif score >= 60:
            emoji = "⚠️"
            label = "中等风险"
        else:
            emoji = "❌"
            label = "高风险"

        st.metric(
            label="综合评分",
            value=f"{score} 分",
            delta=label,
            delta_color="normal" if score >= 80 else "inverse"
        )

        if analysis.summary:
            st.caption(f"{emoji} {analysis.summary}")

    def _render_key_entities(self, analysis):
        """渲染关键要素模块"""
        st.markdown("#### 🗂️ 关键要素")

        if not analysis.key_entities:
            st.caption("暂无关键要素")
            return

        entities_by_category = {}
        for entity in analysis.key_entities:
            entities_by_category.setdefault(entity.category, []).append(entity)

        for category, entities in entities_by_category.items():
            with st.expander(f"**{category}**", expanded=True):
                for entity in entities:
                    st.markdown(f"**{entity.label}：** {entity.value}")

    def _render_risk_profile(self, analysis):
        """渲染风险识别模块"""
        st.markdown("#### ⚠️ 风险识别")

        if not analysis.risks:
            st.success("✅ 未发现明显风险")
            return

        risk_counts = {"high": 0, "medium": 0, "low": 0}
        for risk in analysis.risks:
            risk_counts[risk.level] += 1

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("高风险", risk_counts["high"], delta="需立即处理", delta_color="inverse")
        with col2:
            st.metric("中风险", risk_counts["medium"], delta="建议修改", delta_color="off")
        with col3:
            st.metric("低风险", risk_counts["low"], delta="可选优化", delta_color="off")

        st.markdown("---")

        for risk in analysis.risks:
            if risk.level == "high":
                icon = "🔴"
                border_color = "#ff4b4b"
            elif risk.level == "medium":
                icon = "🟠"
                border_color = "#ffa500"
            else:
                icon = "🟡"
                border_color = "#ffeb3b"

            with st.container():
                st.markdown(
                    f"<div style='border-left: 4px solid {border_color}; padding-left: 10px;'>"
                    f"<strong>{icon} {risk.title}</strong></div>",
                    unsafe_allow_html=True
                )
                st.caption(f"**描述：** {risk.description}")
                st.caption(f"**建议：** {risk.suggestion}")
                if risk.clause_reference:
                    st.caption(f"**位置：** {risk.clause_reference}")

    def _render_compliance_checklist(self, analysis):
        """渲染合规清单模块"""
        st.markdown("#### 📑 合规检查")

        if not analysis.compliance_items:
            st.caption("暂无合规检查项")
            return

        total = len(analysis.compliance_items)
        satisfied = sum(1 for item in analysis.compliance_items if item.status)

        st.progress(satisfied / total if total > 0 else 0, text=f"合规率：{satisfied}/{total}")
        st.markdown("---")

        for item in analysis.compliance_items:
            icon = "✅" if item.status else "❌"
            required_label = "（必需）" if item.required else "（建议）"
            st.markdown(f"{icon} **{item.name}** {required_label}")
            if item.description:
                st.caption(f"   {item.description}")

    def _render_legal_basis(self, analysis):
        """渲染法律依据模块"""
        st.markdown("#### 📚 法律依据")

        if not analysis.legal_bases:
            st.caption("暂无法律依据")
            return

        for basis in analysis.legal_bases:
            with st.expander(f"**{basis.law_name} {basis.article}**"):
                st.caption(f"**关联性：** {basis.relevance}")
                st.markdown("**条文原文：**")
                st.info(basis.content)

    def _render_contract_upload_panel(self):
        """渲染合同上传面板"""
        col_left, col_center, col_right = st.columns([1, 2, 1])

        with col_center:
            with st.container(border=True):
                st.markdown("#### 📎 上传合同")
                st.caption("请先上传合同文件，系统会在上传后自动开始审查。")

                uploaded_file = st.file_uploader(
                    "选择合同文件",
                    type=["pdf", "docx", "doc"],
                    key="contract_review_upload",
                    label_visibility="collapsed"
                )

                button_col1, button_col2 = st.columns(2)
                with button_col1:
                    if st.button("取消", use_container_width=True, key="cancel_contract_upload"):
                        self.session_manager.set_current_show_contract_upload(False)
                        st.session_state.pop("contract_review_upload", None)
                        st.rerun()

                if uploaded_file:
                    try:
                        file_type = uploaded_file.name.split('.')[-1].lower()
                        file_bytes = uploaded_file.getvalue()
                        extracted_text = document_parser.parse_file(file_bytes, file_type)

                        self.session_manager.set_current_uploaded_document({
                            "filename": uploaded_file.name,
                            "content": extracted_text,
                            "type": file_type
                        })
                        st.session_state.pop("contract_review_upload", None)
                        self.session_manager.set_current_show_contract_upload(False)
                        st.session_state.pre_input = "请帮我审查这份合同，指出主要风险并给出修改建议。"
                        st.rerun()
                    except Exception as e:
                        st.error(f"文件解析失败: {str(e)}")

    # ==========================================
    # 案例分析渲染方法
    # ==========================================

    def _render_case_analysis(self, analysis: CaseAnalysis):
        """渲染案例分析结果"""
        # 显示案例标题和摘要（如果有）
        if analysis.case_title:
            st.markdown(f"**{analysis.case_title}**")
        if analysis.summary:
            st.info(analysis.summary)
            st.divider()

        # 模块1：事实摘要
        self._render_fact_summary(analysis)
        st.divider()

        # 模块2：争议焦点
        self._render_dispute_focus(analysis)
        st.divider()

        # 模块3：相关法律条文
        self._render_legal_articles(analysis)
        st.divider()

        # 模块4：法院裁判要旨
        self._render_judicial_opinions(analysis)
        st.divider()

        # 模块5：结论与建议
        self._render_conclusion_suggestions(analysis)

    def _render_fact_summary(self, analysis: CaseAnalysis):
        """渲染事实摘要"""
        st.markdown("#### 📋 事实摘要")

        if not analysis.fact_summary:
            st.caption("暂无事实摘要")
            return

        for idx, item in enumerate(analysis.fact_summary, 1):
            st.markdown(f"**{idx}.** {item.content}")
            if item.evidence:
                st.caption(f"   **依据：** {item.evidence}")
            st.markdown("")

    def _render_dispute_focus(self, analysis: CaseAnalysis):
        """渲染争议焦点"""
        st.markdown("#### ⚔️ 争议焦点")

        if not analysis.dispute_focus:
            st.caption("暂无争议焦点")
            return

        for idx, item in enumerate(analysis.dispute_focus, 1):
            st.markdown(f"**{idx}.** {item.content}")

    def _render_legal_articles(self, analysis: CaseAnalysis):
        """渲染相关法律条文"""
        st.markdown("#### 📜 相关法律条文")

        if not analysis.legal_articles:
            st.caption("暂无法律条文")
            return

        for item in analysis.legal_articles:
            with st.expander(f"**{item.article}**", expanded=False):
                st.markdown(f"**适用理由：** {item.reason}")
                if item.evidence:
                    st.caption(f"**依据：** {item.evidence}")

    def _render_judicial_opinions(self, analysis: CaseAnalysis):
        """渲染法院裁判要旨"""
        st.markdown("#### ⚖️ 法院裁判要旨")

        if not analysis.judicial_opinions:
            st.caption("暂无裁判要旨")
            return

        for idx, item in enumerate(analysis.judicial_opinions, 1):
            st.markdown(f"**{idx}. {item.title}**")
            st.markdown(item.content)
            if item.evidence:
                st.caption(f"   **依据：** {item.evidence}")
            st.markdown("")

    def _render_conclusion_suggestions(self, analysis: CaseAnalysis):
        """渲染结论与建议"""
        st.markdown("#### 💡 结论与建议")

        if analysis.conclusion:
            st.markdown("**结论：**")
            st.success(analysis.conclusion)

        if analysis.suggestions:
            st.markdown("**建议：**")
            for idx, item in enumerate(analysis.suggestions, 1):
                st.markdown(f"**{idx}.** {item.content}")
                if item.evidence:
                    st.caption(f"   **依据：** {item.evidence}")
                st.markdown("")
        elif not analysis.conclusion:
            st.caption("暂无结论与建议")


layout_manager = ThreeColumnLayout()
