# backend/orchestrator.py
from typing import Dict, Any, Union
from pathlib import Path

# Import Agents
from agents.guardrail_agent import GuardrailAgent
from agents.academic_agent import AcademicAgent
from agents.personalization_agent import PersonalizationAgent
# Reranker is kept simple and not included in the main flow for now.

# Import ChromaDB manager for RAG functionality
from backend.chroma_manager import chroma_manager

class StudyBuddyOrchestrator:
    def __init__(self):
        self.guardrail_agent = GuardrailAgent()
        self.academic_agent = AcademicAgent()
        self.personalization_agent = PersonalizationAgent()
        # self.reranker_agent = RerankerAgent() # Can be added if needed

    def process_query(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        routing_trace = []

        try:
            # 1. Guardrail Agent
            routing_trace.append("guardrail")
            guardrail_result = self.guardrail_agent.run(query, context)
            if guardrail_result.get("blocked"):
                return {**guardrail_result, "agent": "guardrail", "routing_trace": "→".join(routing_trace)}

            # 2. Academic Agent (RAG)
            routing_trace.append("academic")
            agent_result = self.academic_agent.ask_academic(query, context)

            
            # 3. Personalization Agent
            if context.get("mode") in ["easy", "exam"]:
                routing_trace.append("personalization")
                final_result = self.personalization_agent.run(agent_result, context)
            else:
                final_result = agent_result
            
            # 4. Build final response
            return {**final_result, "routing_trace": "→".join(routing_trace)}

        except Exception as e:
            return {
                "answer": f"An orchestrator error occurred: {e}",
                "citations": [],
                "agent": "orchestrator_error",
                "routing_trace": "→".join(routing_trace)
            }

# Convenience function for Streamlit app to call
def process_study_query(query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    if context is None:
        context = {}
    orchestrator = StudyBuddyOrchestrator()
    return orchestrator.process_query(query, context)