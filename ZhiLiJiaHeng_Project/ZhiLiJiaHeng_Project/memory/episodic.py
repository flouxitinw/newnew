import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class EpisodicMemory:
    """跨会话情节记忆（Episodic Memory）。

    将每轮 Agent 交互的摘要（问题 + 答复要点 + 质量分）持久化到 JSON 文件，
    供后续会话检索类似历史经验，体现 Agent 的长期记忆能力。

    与 WorkingMemory 的区别：
    - WorkingMemory：会话内消息窗口，容量有限，访问最快
    - EpisodicMemory：跨会话经验库，容量较大，按关键词检索
    """

    MAX_EPISODES = 200

    def __init__(self, storage_path: Optional[Path] = None):
        if storage_path is None:
            storage_path = (
                Path(__file__).resolve().parents[1] / ".app_state" / "episodic_memory.json"
            )
        self._path = storage_path
        self._episodes: List[Dict] = []
        self._load()

    # ──────────────────────────────────────────────────────────
    # 写入
    # ──────────────────────────────────────────────────────────

    def add_episode(
        self,
        query: str,
        response: str,
        quality_score: float = 1.0,
        keywords: Optional[List[str]] = None,
    ) -> None:
        """记录一次 Agent 交互到情节记忆。"""
        episode = {
            "id": uuid.uuid4().hex[:8],
            "timestamp": datetime.now().isoformat(),
            "query": query[:300],
            "response_summary": response[:500],
            "keywords": keywords or _extract_keywords(query),
            "quality_score": round(quality_score, 3),
        }
        self._episodes.append(episode)
        if len(self._episodes) > self.MAX_EPISODES:
            self._episodes = self._episodes[-self.MAX_EPISODES :]
        self._save()

    # ──────────────────────────────────────────────────────────
    # 检索
    # ──────────────────────────────────────────────────────────

    def search_similar(self, query: str, top_k: int = 3) -> List[Dict]:
        """按关键词重叠度检索历史相关经验。"""
        query_words = set(_extract_keywords(query))
        if not query_words:
            return []

        scored: List[tuple] = []
        for ep in self._episodes:
            ep_words = set(ep.get("keywords", []))
            overlap = len(query_words & ep_words)
            if overlap > 0:
                scored.append((overlap * ep.get("quality_score", 1.0), ep))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [ep for _, ep in scored[:top_k]]

    def format_for_context(self, episodes: List[Dict]) -> str:
        """将历史经验格式化为可注入系统提示的文本。"""
        if not episodes:
            return ""

        parts = ["[历史相关经验（供参考）]"]
        for ep in episodes:
            ts = ep.get("timestamp", "")[:10]
            q = ep.get("query", "")[:100]
            s = ep.get("response_summary", "")[:200]
            parts.append(f"• [{ts}] 问：{q}\n  答复要点：{s}")

        return "\n".join(parts)

    # ──────────────────────────────────────────────────────────
    # 持久化
    # ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                self._episodes = data.get("episodes", [])
            except Exception:
                self._episodes = []

    def _save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(
                json.dumps({"episodes": self._episodes}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass


def _extract_keywords(text: str) -> List[str]:
    """从文本中提取2-6字中文词组作为关键词。"""
    stopwords = {"是否", "如何", "什么", "可以", "需要", "问题", "情况", "相关", "分析", "请问", "一个", "这个"}
    words = re.findall(r"[一-鿿]{2,6}", text)
    return list({w for w in words if w not in stopwords})[:20]


# 全局实例
episodic_memory = EpisodicMemory()
