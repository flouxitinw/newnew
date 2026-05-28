import json
import re
from typing import Optional
from models.contract_analysis import (
    CaseAnalysis,
    FactSummaryItem,
    DisputeFocus,
    LegalArticleItem,
    JudicialOpinionItem,
    SuggestionItem
)
from api_handlers.deepseek_handler import deepseek_handler


class CaseAnalyzer:
    """案例分析器 - 专门用于生成结构化的案例分析看板"""

    def analyze_case(self, document_content: str, document_name: str) -> Optional[CaseAnalysis]:
        """
        分析案例文档并返回结构化的案例分析结果

        参数：
        - document_content: 文档内容（案例/判决书）
        - document_name: 文档名称

        返回：CaseAnalysis 对象
        """

        # 构建结构化分析提示词
        prompt = self._build_analysis_prompt(document_content, document_name)

        try:
            # 调用 DeepSeek API
            response = deepseek_handler.call_api(prompt, "doc_analysis")

            if not response.success:
                return None

            # 解析 JSON 响应
            analysis_data = self._extract_json(response.content)

            if not analysis_data:
                return None

            # 转换为数据模型
            return self._parse_to_model(analysis_data)

        except Exception as e:
            print(f"案例分析失败: {str(e)}")
            return None

    def _build_analysis_prompt(self, content: str, filename: str) -> str:
        """构建案例分析提示词"""
        return f"""你是一名资深法律专家。请对以下案例文档进行深度分析，并以 JSON 格式返回结构化数据。

文档名称：{filename}

文档内容：
{content}

请严格按照以下 JSON 格式输出（不要有任何其他文字说明）：

{{
  "case_title": "案例标题（如果能识别）",
  "summary": "一句话总结案例要点",
  "fact_summary": [
    {{
      "content": "事实描述",
      "evidence": "依据：引用原文或段落"
    }}
  ],
  "dispute_focus": [
    {{
      "content": "争议焦点内容"
    }}
  ],
  "legal_articles": [
    {{
      "article": "《XX法》第XX条",
      "reason": "适用理由说明",
      "evidence": "依据：引用说明"
    }}
  ],
  "judicial_opinions": [
    {{
      "title": "要旨标题（如：感情破裂认定）",
      "content": "法院裁判要旨详细内容",
      "evidence": "依据：引用原文"
    }}
  ],
  "conclusion": "分析结论总述",
  "suggestions": [
    {{
      "content": "具体建议内容",
      "evidence": "依据（可选）"
    }}
  ]
}}

要求：
1. 事实摘要：提取与案件核心相关的关键事实，每条都要标注原文依据
2. 争议焦点：列出本案的主要争议点（3-5个）
3. 相关法律条文：列出适用的法律条文及适用理由
4. 法院裁判要旨：总结法院的裁判思路和关键判断
5. 结论与建议：给出可执行的法律建议
6. 禁止编造文档中不存在的事实
7. 所有关键结论都要标注依据

请返回纯 JSON，不要包含任何其他说明文字。"""

    def _extract_json(self, response_text: str) -> Optional[dict]:
        """从响应文本中提取 JSON"""
        try:
            # 尝试直接解析
            return json.loads(response_text)
        except json.JSONDecodeError:
            pass

        # 尝试提取 JSON 代码块
        json_pattern = r"```(?:json)?\s*(\{.*?\})\s*```"
        match = re.search(json_pattern, response_text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass

        # 尝试查找最外层的 {} 包裹的内容
        brace_start = response_text.find("{")
        brace_end = response_text.rfind("}")

        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            try:
                return json.loads(response_text[brace_start : brace_end + 1])
            except json.JSONDecodeError:
                pass

        return None

    def _parse_to_model(self, data: dict) -> CaseAnalysis:
        """将 JSON 数据转换为 CaseAnalysis 对象"""
        try:
            return CaseAnalysis(
                case_title=data.get("case_title", ""),
                summary=data.get("summary", ""),
                fact_summary=[
                    FactSummaryItem(**item)
                    for item in data.get("fact_summary", [])
                ],
                dispute_focus=[
                    DisputeFocus(**item)
                    for item in data.get("dispute_focus", [])
                ],
                legal_articles=[
                    LegalArticleItem(**item)
                    for item in data.get("legal_articles", [])
                ],
                judicial_opinions=[
                    JudicialOpinionItem(**item)
                    for item in data.get("judicial_opinions", [])
                ],
                conclusion=data.get("conclusion", ""),
                suggestions=[
                    SuggestionItem(**item)
                    for item in data.get("suggestions", [])
                ]
            )
        except Exception as e:
            print(f"解析案例分析数据失败: {str(e)}")
            return CaseAnalysis()


# 全局实例
case_analyzer = CaseAnalyzer()
