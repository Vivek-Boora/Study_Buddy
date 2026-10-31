"""
RerankerAgent — hybrid re-ranking of retrieved chunks.

score = 0.75 * vector similarity + 0.25 * keyword overlap, then near-duplicate
chunks (same page, heavy overlap from chunk_overlap) are dropped.

Syllabus documents contain many "administrative" chunks (exam pattern, marks, credits, textbooks).
They match generic requests such as "quiz me on my notes" very well but are useless for learning,
so they are left out unless the question is about them or nothing else was found.
"""
import re
from typing import Any, Dict, List, Optional

STOPWORDS = set("""a an the is are was were be been of in on at to for from by with and or not what which who
whom how why when where does do did can could should would will explain define describe tell me about
give list this that these those it its as into than then there their them your my our you i""".split())
TOKEN = re.compile(r"[a-z0-9]+")
ADMIN = re.compile(
    r"\b(marks?|credits?|cie|see|l-t-p|contact hours|question papers?|internal assessment|internal choice|"
    r"semester end|text ?books?|reference books?|course code|course type|scheme of|weightage|"
    r"e-?resources?|mooc|nptel|unit[- ]wise|two questions|one question)\b", re.I)
# Questions about the course itself (outcomes, exams, units...) need those chunks, so no filtering then.
COURSE_INFO = re.compile(r"\b(course outcomes?|outcomes?|syllabus|exams?|assessment|semesters?|units?|"
                         r"prerequisites?|curriculum|electives?)\b", re.I)


def _terms(text: str) -> set:
    return {t for t in TOKEN.findall(text.lower()) if t not in STOPWORDS and len(t) > 2}


def is_admin(text: str) -> bool:
    """A chunk dominated by exam / course-administration wording rather than subject content."""
    return len(ADMIN.findall(text)) >= 3


class RerankerAgent:
    def __init__(self, keep: int = 4, vector_weight: float = 0.75):
        self.keep = keep
        self.vector_weight = vector_weight

    def rerank_chunks(self, query: str, chunks: List[Dict[str, Any]],
                      context: Dict[str, Any] = None, keep: Optional[int] = None) -> List[Dict[str, Any]]:
        if not chunks:
            return []
        keep = keep or self.keep
        q_terms = _terms(query)
        scored = []
        for c in chunks:
            c_terms = _terms(c.get("content", ""))
            keyword = len(q_terms & c_terms) / len(q_terms) if q_terms else 0.0
            sim = max(0.0, float(c.get("similarity_score", 0.0)))
            c = dict(c, keyword_score=round(keyword, 3), admin=is_admin(c.get("content", "")),
                     rerank_score=round(self.vector_weight * sim + (1 - self.vector_weight) * keyword, 4))
            scored.append(c)
        scored.sort(key=lambda c: c["rerank_score"], reverse=True)

        # Leave out administrative chunks unless the question is about them, or nothing else is left.
        if not (ADMIN.search(query) or COURSE_INFO.search(query)):
            content = [c for c in scored if not c["admin"]]
            if len(content) >= 2:
                scored = content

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
            if len(kept) >= keep:
                break
        return kept
