import requests
from typing import Dict, List

from utils.config import config


class DeliHandler:
    """得理法律 API 客户端（新版 platform.delilegal.com）。

    提供四个方法：
    - search_cases:   语义检索裁判文书列表
    - search_laws:    语义检索法律法规列表
    - get_case_detail: 根据 id 获取案例全文
    - get_law_detail:  根据 id 获取法规全文
    """

    def __init__(self):
        self._base = config.deli_base_url
        self._headers = {
            "Authorization": f"Bearer {config.deli_api_key}",
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------
    # 案例检索
    # POST /api/v1/generice/case/list
    # ------------------------------------------------------------------

    def search_cases(self, query: str, page_size: int = 5) -> List[Dict]:
        payload = {
            "query": query,
            "pageNo": 1,
            "pageSize": min(page_size, 10),
            "sortField": "correlation",
            "sortOrder": "desc",
        }
        try:
            resp = requests.post(
                f"{self._base}/api/v1/generice/case/list",
                headers=self._headers,
                json=payload,
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = (data.get("body") or {}).get("data") or []
            return [self._trim_case(c) for c in raw]
        except Exception as e:
            return [{"error": f"案例检索失败: {e}"}]

    # ------------------------------------------------------------------
    # 法规检索
    # POST /api/v1/generice/law/list
    # ------------------------------------------------------------------

    def search_laws(self, query: str, page_size: int = 5) -> List[Dict]:
        payload = {
            "query": query,
            "pageNo": 1,
            "pageSize": min(page_size, 10),
            "sortField": "correlation",
            "sortOrder": "desc",
        }
        try:
            resp = requests.post(
                f"{self._base}/api/v1/generice/law/list",
                headers=self._headers,
                json=payload,
                timeout=20,
            )
            resp.raise_for_status()
            data = resp.json()
            raw = (data.get("body") or {}).get("data") or []
            return [self._trim_law(law) for law in raw]
        except Exception as e:
            return [{"error": f"法规检索失败: {e}"}]

    # ------------------------------------------------------------------
    # 案例详情
    # GET /api/v1/generice/case/info/{key}
    # ------------------------------------------------------------------

    def get_case_detail(self, case_id: str) -> Dict:
        try:
            resp = requests.get(
                f"{self._base}/api/v1/generice/case/info/{case_id}",
                headers=self._headers,
                timeout=20,
            )
            resp.raise_for_status()
            body = resp.json().get("body") or {}
            # caseDetailContent 是完整判决书，截断 3000 字符
            full_text = (body.get("caseDetailContent") or "")[:3000]
            return {
                "title": body.get("title", ""),
                "court": body.get("court", ""),
                "caseNumber": body.get("caseNumber", ""),
                "judgementDate": body.get("judgementDate", ""),
                "cause": body.get("cause", ""),
                "caseType": body.get("caseType", ""),
                "content": full_text,
            }
        except Exception as e:
            return {"error": f"案例详情获取失败: {e}"}

    # ------------------------------------------------------------------
    # 法规详情
    # GET /api/v1/generice/law/info/{key}
    # ------------------------------------------------------------------

    def get_law_detail(self, law_id: str) -> Dict:
        try:
            resp = requests.get(
                f"{self._base}/api/v1/generice/law/info/{law_id}",
                headers=self._headers,
                params={"merge": "true"},
                timeout=20,
            )
            resp.raise_for_status()
            body = resp.json().get("body") or {}
            full_text = (body.get("lawDetailContent") or "")[:3000]
            return {
                "title": body.get("title", ""),
                "publisherName": body.get("publisherName", ""),
                "levelName": body.get("levelName", ""),
                "timelinessName": body.get("timelinessName", ""),
                "activeDate": body.get("activeDate", ""),
                "content": full_text,
            }
        except Exception as e:
            return {"error": f"法规详情获取失败: {e}"}

    # ------------------------------------------------------------------
    # 格式化（控制返回给 LLM 的 token 量）
    # ------------------------------------------------------------------

    def _trim_case(self, item: Dict) -> Dict:
        return {
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "court": item.get("court", ""),
            "caseNumber": item.get("caseNumber", ""),
            "judgementDate": item.get("judgementDate", ""),
            "caseType": item.get("caseType", ""),
            "publishTypeName": item.get("publishTypeName", ""),
            "content": (item.get("content") or "")[:400],
        }

    def _trim_law(self, item: Dict) -> Dict:
        highlights = [
            {"name": h.get("name", ""), "text": (h.get("text") or "")[:300]}
            for h in (item.get("highlights") or [])[:3]
        ]
        return {
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "publisherName": item.get("publisherName", ""),
            "levelName": item.get("levelName", ""),
            "timelinessName": item.get("timelinessName", ""),
            "activeDate": item.get("activeDate", ""),
            "highlights": highlights,
        }


# 全局实例
deli_handler = DeliHandler()
