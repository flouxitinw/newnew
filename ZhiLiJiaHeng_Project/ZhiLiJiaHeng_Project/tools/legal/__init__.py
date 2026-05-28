from tools.registry import registry
from tools.legal.search_cases import SearchCasesTool
from tools.legal.search_laws import SearchLawsTool
from tools.legal.get_case_detail import GetCaseDetailTool
from tools.legal.get_law_detail import GetLawDetailTool
from tools.legal.legal_research import LegalResearchTool
from tools.legal.review_contract import ReviewContractTool
from tools.legal.analyze_case import AnalyzeCaseTool
from tools.legal.generate_document import GenerateDocumentTool

# 注册所有工具到全局 registry
registry.register(SearchCasesTool())
registry.register(SearchLawsTool())
registry.register(GetCaseDetailTool())
registry.register(GetLawDetailTool())
registry.register(LegalResearchTool())
registry.register(ReviewContractTool())
registry.register(AnalyzeCaseTool())
registry.register(GenerateDocumentTool())
