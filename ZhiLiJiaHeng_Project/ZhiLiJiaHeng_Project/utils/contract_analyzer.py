import json
import re
from typing import Optional
from models.contract_analysis import (
    ContractAnalysis, KeyEntity, RiskItem,
    ComplianceItem, LegalBasis
)
from api_handlers.deepseek_handler import deepseek_handler


class ContractAnalyzer:
    """合同分析器 - 专门用于生成结构化的合同分析看板"""

    def analyze_document(self, document_content: str, document_name: str) -> Optional[ContractAnalysis]:
        """
        分析文档并返回结构化的合同分析结果

        参数：
        - document_content: 文档内容
        - document_name: 文档名称

        返回：ContractAnalysis 对象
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
            print(f"合同分析失败: {str(e)}")
            return None

    def _build_analysis_prompt(self, content: str, filename: str) -> str:
        """构建结构化分析提示词"""
        return f"""你是一名资深合同审查专家。请对以下文档进行深度分析，并以 JSON 格式返回结构化数据。

文档名称：{filename}

文档内容：
{content}

---

请严格按照以下 JSON 格式返回分析结果（不要添加任何额外的解释文字）：

```json
{{
  "overall_score": 75,
  "summary": "该合同整体结构完整，但存在3处中高风险条款需要修改",
  "key_entities": [
    {{
      "label": "合同主体",
      "value": "甲方：XXX公司；乙方：YYY公司",
      "category": "基本信息"
    }},
    {{
      "label": "合同金额",
      "value": "人民币 100万元",
      "category": "金额条款"
    }},
    {{
      "label": "履行期限",
      "value": "2024年1月1日至2024年12月31日",
      "category": "期限条款"
    }},
    {{
      "label": "违约金比例",
      "value": "合同总额的30%",
      "category": "违约条款"
    }},
    {{
      "label": "争议管辖",
      "value": "合同签订地人民法院",
      "category": "基本信息"
    }}
  ],
  "risks": [
    {{
      "title": "违约金比例过高",
      "level": "high",
      "description": "合同约定违约金为合同总额的30%，超过法定上限",
      "suggestion": "建议将违约金比例降至20%以内，或增加'不超过实际损失'的表述",
      "clause_reference": "第8条第2款"
    }},
    {{
      "title": "缺少不可抗力条款",
      "level": "medium",
      "description": "合同未约定不可抗力的处理方式",
      "suggestion": "建议增加不可抗力免责条款",
      "clause_reference": "无"
    }}
  ],
  "compliance_items": [
    {{
      "name": "合同主体明确",
      "required": true,
      "status": true,
      "description": "甲乙双方信息完整"
    }},
    {{
      "name": "争议解决条款",
      "required": true,
      "status": true,
      "description": "已约定仲裁或诉讼管辖"
    }},
    {{
      "name": "不可抗力条款",
      "required": false,
      "status": false,
      "description": "缺失，建议补充"
    }},
    {{
      "name": "保密条款",
      "required": false,
      "status": true,
      "description": "第10条已约定"
    }}
  ],
  "legal_bases": [
    {{
      "law_name": "民法典",
      "article": "第585条",
      "content": "当事人可以约定一方违约时应当根据违约情况向对方支付一定数额的违约金...",
      "relevance": "违约金条款的法律依据"
    }},
    {{
      "law_name": "民法典",
      "article": "第590条",
      "content": "当事人一方因不可抗力不能履行合同的，根据不可抗力的影响，部分或者全部免除责任...",
      "relevance": "不可抗力条款的法律依据"
    }}
  ]
}}
```

要求：
1. 必须返回完整的 JSON 数据，不要有任何其他文字
2. key_entities 提取 5-8 个关键要素
3. risks 列出 3-5 个核心风险，按严重程度排序
4. compliance_items 列出 4-6 个合规检查项
5. legal_bases 列出 2-3 条最相关的法条
6. overall_score 根据风险数量和严重程度综合评分（0-100）
7. 如果文档不是合同，请根据文档类型调整分析维度

请开始分析："""

    def _extract_json(self, text: str) -> Optional[dict]:
        """从文本中提取 JSON 数据"""
        # 尝试直接解析
        try:
            return json.loads(text)
        except:
            pass

        # 尝试提取 ```json ... ``` 中的内容
        json_pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(json_pattern, text, re.DOTALL)

        if matches:
            try:
                return json.loads(matches[0])
            except:
                pass

        # 尝试提取 { ... } 之间的内容
        json_pattern2 = r'\{[\s\S]*\}'
        matches2 = re.findall(json_pattern2, text)

        if matches2:
            try:
                return json.loads(matches2[0])
            except:
                pass

        return None

    def _parse_to_model(self, data: dict) -> ContractAnalysis:
        """将 JSON 数据转换为数据模型"""
        try:
            # 解析关键要素
            key_entities = [
                KeyEntity(**entity)
                for entity in data.get("key_entities", [])
            ]

            # 解析风险项
            risks = [
                RiskItem(**risk)
                for risk in data.get("risks", [])
            ]

            # 解析合规项
            compliance_items = [
                ComplianceItem(**item)
                for item in data.get("compliance_items", [])
            ]

            # 解析法律依据
            legal_bases = [
                LegalBasis(**basis)
                for basis in data.get("legal_bases", [])
            ]

            return ContractAnalysis(
                overall_score=data.get("overall_score", 0),
                summary=data.get("summary", ""),
                key_entities=key_entities,
                risks=risks,
                compliance_items=compliance_items,
                legal_bases=legal_bases
            )

        except Exception as e:
            print(f"数据解析错误: {str(e)}")
            return ContractAnalysis()


# 全局实例
contract_analyzer = ContractAnalyzer()
