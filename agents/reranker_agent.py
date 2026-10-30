"""
RerankerAgent — hybrid re-ranking of retrieved chunks.

score = 0.75 * vector similarity + 0.25 * keyword overlap, then near-duplicate
chunks (same page, heavy overlap from chunk_overlap) are dropped.
"""
import re
from typing import Any, Dict, List

STOPWORDS = set("""a an the is are was were be been of in on at to for from by with and or not what which who
whom how why when where does do did can could should would will explain define describe tell me about
give list this that these those it its as into than then there their them your my our you i""".split())
TOKEN = re.compile(r"[a-z0-9]+")


def _terms(text: str) -> set:
    return {t for t in TOKEN.findall(text.lower()) if t not in STOPWORDS and len(t) > 2}


class RerankerAgent:
    def __init__(self, keep: int = 4, vector_weight: float = 0.75):
        self.keep = keep
        self.vector_weight = vector_weight

    def rerank_chunks(self, query: str, chunks: List[Dict[str, Any]],
                      context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        if not chunks:
            return []
        q_terms = _terms(query)
        scored = []
        for c in chunks:
            c_terms = _terms(c.get("content", ""))
            keyword = len(q_terms & c_terms) / len(q_terms) if q_terms else 0.0
            sim = max(0.0, float(c.get("similarity_score", 0.0)))
            c = dict(c, keyword_score=round(keyword, 3),
                     rerank_score=round(self.vector_weight * sim + (1 - self.vector_weight) * keyword, 4))
            scored.append(c)
        scored.sort(key=lambda c: c["rerank_score"], reverse=True)

        kept: List[Dict[str, Any]] = []
        for c in scored:
            terms = _terms(c["content"])
            duplicate = any(
                k["source_file"] == c["source_file"] and terms
                and len(terms & _terms(k["content"])) / len(terms) > 0.85
                for k in kept
            )
            if not duplicate:
                kept.append(c)
            if len(kept) >= self.keep:
                break
        return kept
