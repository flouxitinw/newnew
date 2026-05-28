from typing import Dict, List, Optional


class SemanticMemory:
    """语义记忆接口（Semantic Memory）— 当前为 stub，待接入向量数据库。

    定义嵌入检索接口，未来可接入 Chroma / FAISS + embedding 模型实现
    基于语义相似度的法律知识检索（区别于 EpisodicMemory 的关键词匹配）。

    与 EpisodicMemory 的层次差异：
    - EpisodicMemory：具体事件（问答对），关键词检索，轻量持久化
    - SemanticMemory：通用法律知识（条文摘要、判例要旨），向量检索，高召回率
    """

    def store(self, text: str, metadata: Optional[Dict] = None) -> None:
        """存储文本到语义记忆库（待实现：需 embedding 模型）。"""
        pass

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        """语义相似度检索（待实现：需向量数据库）。"""
        return []

    def is_available(self) -> bool:
        """当前 stub 实现不可用，接入向量库后返回 True。"""
        return False


# 全局实例（接口占位，保证导入路径稳定）
semantic_memory = SemanticMemory()
