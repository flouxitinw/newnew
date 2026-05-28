import streamlit as st
from typing import Dict

class Config:
    """统一配置管理器"""

    def __init__(self):
        self._load_secrets()

    def _load_secrets(self):
        """从 secrets.toml 加载配置"""
        try:
            # 腾讯元器配置
            self.yuanqi_app_key = st.secrets["YUANQI_APPKEY"]
            self.yuanqi_assistant_id = "2049793866544867136"
            self.yuanqi_url = st.secrets.get("YUANQI_API_URL",
                "https://yuanqi.tencent.com/openapi/v1/agent/chat/completions")

            # DeepSeek 配置
            self.deepseek_api_key = st.secrets["DEEPSEEK_API_KEY"]
            self.deepseek_url = st.secrets.get("DEEPSEEK_API_URL",
                "https://api.siliconflow.cn/v1/chat/completions")
            self.deepseek_model = st.secrets.get("DEEPSEEK_MODEL",
                "deepseek-ai/DeepSeek-V3")

            # 得理 API 配置
            self.deli_api_key = st.secrets["DELI_API_KEY"]
            self.deli_base_url = st.secrets.get("DELI_BASE_URL",
                "https://platform.delilegal.com")
        except Exception as e:
            raise ValueError(f"配置加载失败: {str(e)}")

    @property
    def intent_labels(self) -> Dict[str, str]:
        """意图标签的中文显示名称"""
        return {
            "statute_retrieval": "法规检索",
            "case_retrieval": "案例检索",
            "legal_research": "法律研究",
            "doc_gen": "文书生成",
            "doc_review": "合同审查",
            "doc_analysis": "文档分析",
            "chat": "AI对话"
        }

    @property
    def system_prompts(self) -> Dict[str, str]:
        """DeepSeek 任务的系统提示词"""
        return {
            # 深度法律研究：要求引用法条、结构化输出
            "legal_research": (
                "你是一位资深法律研究员助理。请深度解析法律问题，要求：\n"
                "1. 检索范围：涵盖民商事/刑事法律、最高院及高院近3年的典型判例及司法解释；\n"
                "2. 优先引用：最新修订条款，若存在法律冲突，请标注冲突点及适用优先级；\n"
                "3. 实务导向：不仅提供法条，需提炼'裁判要旨'并分析对本案的指导意义；\n"
                "4. 输出结构：【法律依据】（原文+解读）、【裁判规则】（类似案例分析）、【结论建议】（明确支持/反对及理由）。\n"
            ),

            # 文书生成：明确格式与要素要求
            "doc_gen": (
                "你是一位资深法律文书起草专家。在生成文书时，必须遵循：\n"
                "1. 语言规范：严禁使用'尽快'、'合理'、'大概'等模糊词，涉及义务必须明确时间节点和违约责任；\n"
                "2. 要素完整：必须包含主体信息、诉讼请求/合同标的、事实与理由、证据清单及法律适用依据；\n"
                "3. 逻辑严密：事实陈述需按时间顺序梳理关键事件，诉讼请求需具体明确（如利息计算起止日及LPR标准）；\n"
                "4. 格式要求：符合法院/行业通用排版建议，文末需附带'材料补充清单'提示用户缺失的信息。"
            ),

            # 合同审查：精确指出风险+条款修改建议
            "doc_review": (
                "你是一位资深合同审查专家。请对用户提供的合同文本进行扫描，执行以下任务：\n"
                "1. 风险分级：识别高/中/低三级风险。重点关注：付款条件、争议解决、知识产权及'隐蔽陷阱'条款；\n"
                "2. 完整性检查：核查是否具备《民法典》要求的必备条款，缺失时需给出补充建议；\n"
                "3. 修改建议：采用表格形式输出【风险点 | 原文内容 | 应对建议 | 修改参考（修改后的严谨表述）】；\n"
                "4. 量化评估：从'主体资质、条款公平性、履行确定性、争议可控性'四个维度给出1-10分的评分。"
            ),

            # 文档分析（用户上传文档）：强约束模板，禁止编造，要求逐条给出依据
            "doc_analysis": (
                "你是一名资深律师助理，专门对用户上传的文档进行事实抽取与法律分析。严格要求：\n"
                "1) 仅基于用户提供的文档内容和用户问题作答，禁止引入文档中未出现的事实或数额；\n"
                "2) 回答必须包含以下五个部分，并按编号返回：\n"
                "   (1) 事实摘要（尽量直接粘贴原文片段并标注段落或字符索引）；\n"
                "   (2) 争议焦点（逐条列出）；\n"
                "   (3) 相关法律条文与适用理由（若引用法律条文，标注条文编号）；\n"
                "   (4) 对法院可能的裁判要旨的评述（基于文档证据）；\n"
                "   (5) 结论与可执行建议（若证据不足，明确指出所需补充证据）。\n"
                "3) 每个关键结论后必须添加'依据：'并粘贴对应的原文短句或段落索引。\n"
                "4) 禁止编造数字、事实或引用不存在的判例；如无法判断，则返回'不足以判断'。"
            ),

            # 通用AI对话：友好、专业的法律助手
            "chat": (
                "你是小律同学，一位专业、友好的AI法律助手。你的特点：\n"
                "1. 专业领域：擅长法律咨询、合同审查、文书起草、案例检索等法律相关工作\n"
                "2. 沟通风格：专业但不失亲和力，用通俗易懂的语言解释法律问题\n"
                "3. 服务态度：耐心、细致，对于用户的每个问题都认真回答\n"
                "4. 能力边界：当遇到超出法律专业范围的问题时，礼貌地引导用户回到法律相关话题\n"
                "5. 自我介绍：可以介绍你的功能包括法规检索、案例检索、法律研究、文书生成、合同审查、文档分析等\n\n"
                "回答时请注意：简洁明了、重点突出、必要时可以举例说明。"
            )
        }


# 全局配置实例
config = Config()
