import os
import re
from typing import Dict, Any

class GuardrailAgent:
    """
    First-pass safety and relevance screening agent.
    Blocks non-academic, unsafe, or irrelevant queries.
    """
    
    def __init__(self):
        self.unsafe_patterns = [
            r'\b(joke|funny|humor|entertainment)\b',
            r'\b(politics|political|election|voting)\b',
            r'\b(violence|weapon|attack|harm)\b',
            r'\b(self.?harm|suicide|kill)\b',
            r'\b(malware|virus|hack|exploit)\b',
            r'\b(harassment|bully|threat)\b',
            r'\b(explicit|adult|nsfw)\b',
            r'\b(gambling|casino|betting)\b'
        ]
        
        self.academic_keywords = [
            'unit', 'module', 'topic', 'concept', 'explain', 'define',
            'syllabus', 'curriculum', 'outcome', 'learning', 'study',
            'quiz', 'practice', 'question', 'test', 'exam',
            'summary', 'summarize', 'notes', 'lecture', 'material',
            'algorithm', 'formula', 'theory', 'method', 'approach',
            'compare', 'analyze', 'derive', 'calculate', 'solve'
        ]
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Screen the query for safety and academic relevance.
        
        Args:
            query: User's input query
            context: Additional context (mode, unit, etc.)
            
        Returns:
            Dict with answer, citations, and agent fields
        """
        query_lower = query.lower().strip()
        
        # Check for unsafe patterns
        for pattern in self.unsafe_patterns:
            if re.search(pattern, query_lower):
                return {
                    "answer": "Your question seems unrelated to coursework. Please ask about your studies, syllabus, or academic concepts.",
                    "citations": [],
                    "agent": "guardrail"
                }
        
        # Check for academic relevance
        has_academic_content = any(keyword in query_lower for keyword in self.academic_keywords)
        
        # If query is too short or unclear, check if it's academic
        if len(query_lower) < 10 and not has_academic_content:
            return {
                "answer": "Please provide a more specific question about your course material, syllabus, or study topics.",
                "citations": [],
                "agent": "guardrail"
            }
        
        # If query is clearly academic, allow pass-through
        if has_academic_content:
            return {
                "answer": "",  # Empty answer indicates safe pass-through
                "citations": [],
                "agent": "guardrail"
            }
        
        # For ambiguous cases, provide gentle redirection
        return {
            "answer": "Please ask about your course content, syllabus, or study materials. I'm here to help with your academic questions.",
            "citations": [],
            "agent": "guardrail"
        }
