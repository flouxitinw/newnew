import requests
from typing import Literal
from utils.config import config

IntentType = Literal[
    "statute_retrieval",   # 法规检索
    "case_retrieval",      # 案例检索
    "legal_research",      # 法律研究
    "doc_gen",             # 文书生成
    "doc_review",          # 合同审查
    "doc_analysis",        # 文档分析（上传文档后）
    "chat"                 # 通用 AI 对话（无明显意图时的兜底）
]


class IntentRouter:
    """基于 LLM 的意图识别路由器"""

    def __init__(self):
        self.config = config

    def classify_intent(self, user_input: str, has_document: bool = False) -> IntentType:
        """
        使用 DeepSeek 进行意图分类

        关键改进：
        1. 将原来的 YUANQI 拆分为 statute_retrieval 和 case_retrieval
        2. 重命名其他标签以更清晰
        3. 增强分类 prompt 的精确性
        """

        # 先做轻量启发式判断，优先把短问候、空输入等归到 chat
        short = user_input.strip().lower()
        if not short:
            return "chat"

        greetings = ["你好", "您好", "hi", "hello", "hey", "早上好", "晚上好"]
        if any(g in short for g in greetings) and len(short) <= 12:
            return "chat"

        # 对非常短的非命令型输入也优先归到 chat
        if len(short) <= 6:
            return "chat"

        doc_context = ""
        if has_document:
            doc_context = "\n注意：用户已上传了一个文档，请重点判断用户是想「审查」该文档（doc_review）还是仅「分析/理解」其内容（doc_analysis）。\n"

        router_prompt = f"""你是一个法律意图识别专家。请将用户的问题精确分类到以下六个标签之一。

分类标准：
1. statute_retrieval：查询具体法律条文、法规原文、司法解释条款
   示例：
   - "民法典第 1087 条的内容是什么"
   - "查询劳动合同法关于试用期的规定"
   - "婚姻法关于财产分割的条文"

2. case_retrieval：检索法院判例、案例、裁判文书
   示例：
   - "检索深圳关于婚内财产协议的案例"
   - "找一些类似的离婚纠纷判决"
   - "查询知识产权侵权的典型案例"

3. legal_research：深度法理分析、学术性研究、法律难题解析
   示例：
   - "深度研究居住权的法律适用问题"
   - "分析夫妻共同债务的认定标准"
   - "论述知识产权保护与公共利益的平衡"

4. doc_gen：起草合同、协议、法律文书、起诉状等
   示例：
   - "帮我生成一份合伙协议草案"
   - "起草一份离婚协议书"
   - "生成劳动合同模板"

5. doc_review：审查合同、分析文书风险、找合同陷阱（关键特征：用户要求"审查""审阅""找风险""找陷阱""修改建议"）
   示例：
   - "请帮我审查以下合同条款"
   - "分析这份协议的法律风险"
   - "这份合同有什么问题"
   - "帮我审一下这份合同"

6. doc_analysis：分析已上传的文档内容、提取信息、总结归纳（关键特征：用户要求"分析内容""总结""提取信息""解释条款"）
   示例：
   - "分析这份合同的违约条款"
   - "这篇文章讲了什么"
   - "提取合同中的关键信息"

重要区分：
- doc_review 侧重于风险评估、合规检查、条款陷阱识别、给出修改建议
- doc_analysis 侧重于理解文档内容、提取信息、归纳总结
- 如果用户明确使用了"审查""审阅""找风险""找问题"等词，应归类为 doc_review
- 如果用户只是要求"分析""解读""理解"文档内容，应归类为 doc_analysis
{doc_context}
要求：
- 只输出标签名（statute_retrieval/case_retrieval/legal_research/doc_gen/doc_review/doc_analysis）
- 不输出任何解释、标点或额外文字
- 如果包含"查""检索""找案例"等关键词，优先考虑检索类意图
- 如果提到具体法条编号，分类为 statute_retrieval
- 如果提到"案例""判决""裁判"，分类为 case_retrieval

用户问题："{user_input}"

分类标签："""

        headers = {
            "Authorization": f"Bearer {self.config.deepseek_api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.config.deepseek_model,
            "messages": [{"role": "user", "content": router_prompt}],
            "temperature": 0.0,
            "max_tokens": 20,
            "stream": True,
        }

        try:
            import json as _json
            intent_chunks = []
            with requests.post(
                self.config.deepseek_url,
                headers=headers,
                json=payload,
                stream=True,
                timeout=10,
            ) as response:
                response.raise_for_status()
                for raw in response.iter_lines(decode_unicode=True):
                    if not raw:
                        continue
                    line = raw.strip()
                    if not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = _json.loads(data)
                        text = chunk["choices"][0].get("delta", {}).get("content") or ""
                        intent_chunks.append(text)
                    except (_json.JSONDecodeError, KeyError):
                        continue
            intent = "".join(intent_chunks).strip().lower()

            valid_intents = [
                "statute_retrieval",
                "case_retrieval",
                "legal_research",
                "doc_gen",
                "doc_review",
                "doc_analysis",
                "chat"
            ]

            for tag in valid_intents:
                if tag in intent:
                    return tag

            # LLM 输出无法匹配时，降级到关键词规则
            return self._keyword_fallback(user_input, has_document)

        except Exception as e:
            print(f"路由器错误: {str(e)}")
            # API 失败时降级到关键词规则，而不是直接返回 chat
            return self._keyword_fallback(user_input, has_document)

    def _keyword_fallback(self, user_input: str, has_document: bool) -> IntentType:
        """API 不可用时的关键词规则兜底分类。"""
        text = user_input.strip().lower()

        if has_document:
            if any(k in text for k in ["审查", "审阅", "找风险", "找问题", "修改建议", "有什么问题", "风险"]):
                return "doc_review"
            return "doc_analysis"

        if any(k in text for k in ["生成", "起草", "帮我写", "写一份", "文书", "合同模板", "协议模板", "起诉状"]):
            return "doc_gen"

        if any(k in text for k in ["案例", "判决", "裁判文书", "检索案", "找案", "类似案"]):
            return "case_retrieval"

        if any(k in text for k in ["第", "条", "法条", "条款", "法规", "规定", "司法解释"]):
            return "statute_retrieval"

        if any(k in text for k in ["审查", "合同审", "审阅", "风险条款"]):
            return "doc_review"

        if any(k in text for k in ["研究", "分析", "探讨", "论述", "法律问题", "怎么认定", "如何处理"]):
            return "legal_research"

        return "chat"

    def get_intent_display_name(self, intent: IntentType) -> str:
        """获取意图的中文显示名称"""
        return self.config.intent_labels.get(intent, "未知意图")


# 全局路由器实例
router = IntentRouter()
