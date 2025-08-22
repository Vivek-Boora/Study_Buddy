import sys
import os
from typing import Dict, Any, List

# Add agents to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents'))

from guardrail_agent import GuardrailAgent
from academic_agent import AcademicAgent
from quiz_agent import QuizAgent
from summarizer_agent import SummarizerAgent
from personalization_agent import PersonalizationAgent
from reranker_agent import RerankerAgent

class StudyBuddyOrchestrator:
    """
    Central orchestrator that manages routing between agents and coordinates the workflow.
    Always calls GuardrailAgent first, then routes to specialized agents based on query content.
    """
    
    def __init__(self):
        self.guardrail_agent = GuardrailAgent()
        self.academic_agent = AcademicAgent()
        self.quiz_agent = QuizAgent()
        self.summarizer_agent = SummarizerAgent()
        self.personalization_agent = PersonalizationAgent()
        self.reranker_agent = RerankerAgent()
        
        # Routing patterns
        self.quiz_patterns = ['quiz', 'practice', 'questions', 'mcq', 'test me', 'exam prep']
        self.syllabus_patterns = ['syllabus', 'unit', 'module', 'course outcomes', 'co', 'po', 'curriculum']
        self.summary_patterns = ['summarize', 'summary', 'short notes', 'revise', 'revision']
    
    def process_query(self, user_query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Main entry point for processing user queries.
        
        Args:
            user_query: User's input query
            context: Optional context dict with mode, unit, topic, etc.
            
        Returns:
            Final response dict with answer, citations, and metadata
        """
        if context is None:
            context = {}
        
        routing_trace = []
        
        try:
            # Step 1: Always call GuardrailAgent first
            routing_trace.append("guardrail")
            guardrail_result = self.guardrail_agent.run(user_query, context)
            
            # Check if guardrail blocked the query
            if guardrail_result.get("answer"):
                # Guardrail returned a refusal message
                return {
                    "answer": guardrail_result["answer"],
                    "citations": guardrail_result["citations"],
                    "agent": guardrail_result["agent"],
                    "routing_trace": "→".join(routing_trace),
                    "finalized_by": None
                }
            
            # Step 2: Route to specialized agent
            specialized_agent, agent_context = self._route_to_agent(user_query, context)
            routing_trace.append(specialized_agent)
            
            # Step 3: Execute specialized agent
            agent_result = self._execute_agent(specialized_agent, user_query, agent_context)
            
            # Step 4: Apply personalization if requested
            if self._should_apply_personalization(context):
                routing_trace.append("personalization")
                final_result = self._apply_personalization(agent_result, context)
            else:
                final_result = agent_result
            
            # Step 5: Build final response
            return self._build_final_response(final_result, routing_trace, context)
            
        except Exception as e:
            return self._handle_orchestrator_error(str(e), routing_trace)
    
    def _route_to_agent(self, query: str, context: Dict[str, Any]) -> tuple:
        """
        Determine which specialized agent should handle the query.
        
        Returns:
            Tuple of (agent_name, agent_context)
        """
        query_lower = query.lower()
        
        # Check for quiz patterns
        if any(pattern in query_lower for pattern in self.quiz_patterns):
            return "quiz", self._build_quiz_context(context)
        
        # Check for syllabus patterns
        elif any(pattern in query_lower for pattern in self.syllabus_patterns):
            return "academic", self._build_syllabus_context(context)
        
        # Check for summary patterns
        elif any(pattern in query_lower for pattern in self.summary_patterns):
            return "summarizer", self._build_summary_context(context)
        
        # Default: academic agent with notes collection
        else:
            return "academic", self._build_notes_context(context)
    
    def _build_quiz_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build context for QuizAgent."""
        quiz_context = context.copy()
        
        # Extract quiz-specific parameters
        if 'count' not in quiz_context:
            quiz_context['count'] = 10
        
        if 'type' not in quiz_context:
            quiz_context['type'] = 'mixed'
        
        return quiz_context
    
    def _build_syllabus_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build context for AcademicAgent with syllabus collection."""
        syllabus_context = context.copy()
        syllabus_context['source_collection'] = 'syllabus_collection'
        return syllabus_context
    
    def _build_notes_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build context for AcademicAgent with notes collection."""
        notes_context = context.copy()
        notes_context['source_collection'] = 'notes_collection'
        return notes_context
    
    def _build_summary_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build context for SummarizerAgent."""
        summary_context = context.copy()
        
        # Set default parameters for summarization
        if 'top_k' not in summary_context:
            summary_context['top_k'] = 8
        
        if 'max_bullets' not in summary_context:
            summary_context['max_bullets'] = 8
        
        return summary_context
    
    def _execute_agent(self, agent_name: str, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the specified agent."""
        try:
            if agent_name == "quiz":
                return self.quiz_agent.run(query, context)
            elif agent_name == "academic":
                return self.academic_agent.run(query, context)
            elif agent_name == "summarizer":
                return self.summarizer_agent.run(query, context)
            else:
                raise ValueError(f"Unknown agent: {agent_name}")
        except Exception as e:
            return self._handle_agent_error(agent_name, str(e))
    
    def _should_apply_personalization(self, context: Dict[str, Any]) -> bool:
        """Check if personalization should be applied."""
        mode = context.get('mode', '').lower()
        return mode in ['easy', 'exam']
    
    def _apply_personalization(self, agent_result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Apply personalization to the agent result."""
        try:
            personalization_context = {
                'original_answer': agent_result.get('answer'),
                'original_citations': agent_result.get('citations', []),
                'source_agent': agent_result.get('agent', 'unknown'),
                'desired_mode': context.get('mode', 'easy')
            }
            
            return self.personalization_agent.run("", personalization_context)
            
        except Exception as e:
            print(f"Personalization error: {e}")
            # Return original result if personalization fails
            return agent_result
    
    def _build_final_response(self, final_result: Dict[str, Any], routing_trace: List[str], 
                            context: Dict[str, Any]) -> Dict[str, Any]:
        """Build the final response with all metadata."""
        response = {
            "answer": final_result.get("answer"),
            "citations": final_result.get("citations", []),
            "agent": final_result.get("agent"),
            "routing_trace": "→".join(routing_trace)
        }
        
        # Add personalization metadata if applied
        if final_result.get("finalized"):
            response["finalized_by"] = final_result.get("agent")
            response["source_agent"] = final_result.get("source_agent")
        else:
            response["finalized_by"] = None
        
        # Add debug information if requested
        if context.get('debug'):
            response["debug"] = {
                "collections_queried": self._get_collections_queried(context),
                "context_keys": list(context.keys()),
                "routing_decisions": routing_trace
            }
        
        return response
    
    def _get_collections_queried(self, context: Dict[str, Any]) -> List[str]:
        """Get list of collections that were queried."""
        collections = []
        
        if context.get('source_collection'):
            collections.append(context['source_collection'])
        
        # Add default collections based on context
        if context.get('unit') or context.get('module'):
            collections.extend(['syllabus_collection', 'notes_collection'])
        
        return list(set(collections)) if collections else ['notes_collection']
    
    def _handle_agent_error(self, agent_name: str, error: str) -> Dict[str, Any]:
        """Handle errors from individual agents."""
        return {
            "answer": f"Sorry, the {agent_name} agent encountered an error: {error}. Please try again.",
            "citations": [],
            "agent": agent_name
        }
    
    def _handle_orchestrator_error(self, error: str, routing_trace: List[str]) -> Dict[str, Any]:
        """Handle errors in the orchestrator."""
        return {
            "answer": f"Sorry, I encountered an error while processing your request: {error}. Please try again.",
            "citations": [],
            "agent": "orchestrator",
            "routing_trace": "→".join(routing_trace),
            "finalized_by": None
        }
    
    def get_agent_status(self) -> Dict[str, str]:
        """Get status of all agents."""
        return {
            "guardrail": "ready",
            "academic": "ready", 
            "quiz": "ready",
            "summarizer": "ready",
            "personalization": "ready",
            "reranker": "ready"
        }
    
    def get_routing_info(self) -> Dict[str, List[str]]:
        """Get information about routing patterns."""
        return {
            "quiz_patterns": self.quiz_patterns,
            "syllabus_patterns": self.syllabus_patterns,
            "summary_patterns": self.summary_patterns
        }


# Convenience function for easy access
def process_study_query(user_query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Convenience function to process a study query.
    
    Args:
        user_query: User's input query
        context: Optional context dict
        
    Returns:
        Processed response from the orchestrator
    """
    orchestrator = StudyBuddyOrchestrator()
    return orchestrator.process_query(user_query, context)
