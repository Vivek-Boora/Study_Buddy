"""
Thin façade over the LangGraph workflow (backend/graph.py), kept so older imports such as
`from backend.orchestrator import StudyBuddyOrchestrator, process_study_query` still work.
"""
from typing import Any, Dict, Optional

from backend.graph import run_study_graph, study_graph


class StudyBuddyOrchestrator:
    graph = study_graph

    def process_query(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        context = context or {}
        return run_study_graph(
            user_id=context.get("user_id") or context.get("username") or "guest",
            question=query,
            conversation_id=context.get("conversation_id", "default"),
            mode=context.get("mode", "standard"),
            use_documents=context.get("use_documents", True),
            sources=context.get("sources"),
        )

    process_study_query = process_query

    def get_mermaid(self) -> str:
        return self.graph.get_graph().draw_mermaid()


def process_study_query(query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    return StudyBuddyOrchestrator().process_query(query, context)
