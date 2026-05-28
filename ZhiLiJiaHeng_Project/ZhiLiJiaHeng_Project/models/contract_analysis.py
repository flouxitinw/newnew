from dataclasses import dataclass, field
from typing import List, Literal


@dataclass
class KeyEntity:
    """合同关键要素"""
    label: str          # 要素名称（如"合同主体"）
    value: str          # 要素值（如"甲方：XXX公司"）
    category: str       # 分类（基本信息/金额条款/期限条款/违约条款）


@dataclass
class RiskItem:
    """风险项"""
    title: str                                      # 风险标题
    level: Literal["high", "medium", "low"]        # 风险级别
    description: str                                # 风险描述
    suggestion: str                                 # 应对建议
    clause_reference: str = ""                      # 关联条款位置


@dataclass
class ComplianceItem:
    """合规检查项"""
    name: str                  # 检查项名称
    required: bool             # 是否必需
    status: bool               # 是否合规（True=已满足，False=缺失）
    description: str = ""      # 说明


@dataclass
class LegalBasis:
    """法律依据"""
    law_name: str              # 法律名称（如"民法典"）
    article: str               # 条款编号（如"第234条"）
    content: str               # 条款原文
    relevance: str             # 关联性说明


@dataclass
class ContractAnalysis:
    """合同分析结果（完整看板数据）"""
    # 模块1：关键要素
    key_entities: List[KeyEntity] = field(default_factory=list)

    # 模块2：风险分布
    risks: List[RiskItem] = field(default_factory=list)

    # 模块3：合规清单
    compliance_items: List[ComplianceItem] = field(default_factory=list)

    # 模块4：法律依据
    legal_bases: List[LegalBasis] = field(default_factory=list)

    # 额外：综合评分
    overall_score: int = 0  # 0-100分
    summary: str = ""       # 一句话总结


# ==========================================
# 案例分析相关数据模型
# ==========================================

@dataclass
class FactSummaryItem:
    """事实摘要条目"""
    content: str          # 事实内容
    evidence: str         # 依据/证据引用


@dataclass
class DisputeFocus:
    """争议焦点"""
    content: str          # 争议点内容


@dataclass
class LegalArticleItem:
    """法律条文条目"""
    article: str          # 法条名称（如"《婚姻法》第二十五条"）
    reason: str           # 适用理由
    evidence: str         # 依据


@dataclass
class JudicialOpinionItem:
    """法院裁判要旨条目"""
    title: str            # 要旨标题
    content: str          # 要旨内容
    evidence: str         # 依据


@dataclass
class SuggestionItem:
    """建议条目"""
    content: str          # 建议内容
    evidence: str = ""    # 依据（可选）


@dataclass
class CaseAnalysis:
    """案例分析结果（完整看板数据）"""
    # 模块1：事实摘要
    fact_summary: List[FactSummaryItem] = field(default_factory=list)

    # 模块2：争议焦点
    dispute_focus: List[DisputeFocus] = field(default_factory=list)

    # 模块3：相关法律条文
    legal_articles: List[LegalArticleItem] = field(default_factory=list)

    # 模块4：法院裁判要旨
    judicial_opinions: List[JudicialOpinionItem] = field(default_factory=list)

    # 模块5：结论与建议
    conclusion: str = ""                                    # 结论
    suggestions: List[SuggestionItem] = field(default_factory=list)  # 建议列表

    # 额外：案例基本信息
    case_title: str = ""       # 案例标题（可选）
    summary: str = ""          # 一句话总结（可选）
