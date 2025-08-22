import sys
import os
from typing import Dict, Any, List, Union

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from llm_chain import LLMChain  # TODO: Implement this interface

class PersonalizationAgent:
    """
    Personalization agent that reformats and adapts another agent's output.
    Supports easy mode and exam mode without altering facts or citations.
    """
    
    def __init__(self):
        self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Reformat content based on the desired mode (easy or exam).
        
        Args:
            query: User's personalization request
            context: Dict with original_answer, original_citations, source_agent, desired_mode
            
        Returns:
            Dict with reformatted answer, preserved citations, and finalized flag
        """
        # Extract personalization parameters
        original_answer = context.get('original_answer')
        original_citations = context.get('original_citations', [])
        source_agent = context.get('source_agent', 'unknown')
        desired_mode = context.get('desired_mode', 'easy')
        
        if not original_answer:
            return self._handle_missing_content()
        
        try:
            # Determine the mode from context or query
            mode = self._determine_mode(query, desired_mode)
            
            # Reformat the content based on mode
            reformatted_answer = self._reformat_content(original_answer, mode, source_agent)
            
            # Preserve citations (never alter them)
            preserved_citations = self._preserve_citations(original_citations)
            
            return {
                "answer": reformatted_answer,
                "citations": preserved_citations,
                "agent": "personalization",
                "finalized": True,
                "source_agent": source_agent
            }
            
        except Exception as e:
            return self._handle_error(str(e), original_answer, original_citations, source_agent)
    
    def _determine_mode(self, query: str, context_mode: str) -> str:
        """Determine the personalization mode from query and context."""
        query_lower = query.lower()
        
        # Check query for mode indicators
        if any(phrase in query_lower for phrase in ['easy mode', 'simple', 'explain like', 'new to', 'beginner']):
            return 'easy'
        elif any(phrase in query_lower for phrase in ['exam mode', 'quick', 'bullet', 'essentials', 'key points']):
            return 'exam'
        
        # Default to context mode
        return context_mode.lower()
    
    def _reformat_content(self, content: Union[str, List[str]], mode: str, source_agent: str) -> Union[str, List[str]]:
        """Reformat content based on the specified mode."""
        if mode == 'easy':
            return self._apply_easy_mode(content, source_agent)
        elif mode == 'exam':
            return self._apply_exam_mode(content, source_agent)
        else:
            # Default mode - return as is
            return content
    
    def _apply_easy_mode(self, content: Union[str, List[str]], source_agent: str) -> Union[str, List[str]]:
        """Apply easy mode formatting - simplify language and add explanations."""
        if isinstance(content, list):
            # Handle list content (e.g., from QuizAgent or SummarizerAgent)
            return self._simplify_list_content(content, source_agent)
        else:
            # Handle string content (e.g., from AcademicAgent)
            return self._simplify_text_content(content, source_agent)
    
    def _apply_exam_mode(self, content: Union[str, List[str]], source_agent: str) -> Union[str, List[str]]:
        """Apply exam mode formatting - compress to essentials and use bullet points."""
        if isinstance(content, list):
            # Handle list content
            return self._compress_list_content(content, source_agent)
        else:
            # Handle string content
            return self._compress_text_content(content, source_agent)
    
    def _simplify_list_content(self, content_list: List[str], source_agent: str) -> List[str]:
        """Simplify list content for easy mode."""
        simplified_items = []
        
        for item in content_list:
            # Simplify language and add explanations for complex terms
            simplified_item = self._simplify_language(item)
            simplified_items.append(simplified_item)
        
        return simplified_items
    
    def _simplify_text_content(self, content: str, source_agent: str) -> str:
        """Simplify text content for easy mode."""
        # Use LLM to simplify the content
        prompt = f"""
        Rewrite the following content in simple, beginner-friendly language.
        Keep all the important information but make it easier to understand.
        Use simple words, short sentences, and clear explanations.
        
        Original Content:
        {content}
        
        Simplified Version:
        """
        
        try:
            # Mock LLM call - replace with actual implementation
            simplified = self.llm_chain.call(prompt)
            return simplified.strip()
        except Exception as e:
            # Fallback: basic simplification
            return self._basic_simplification(content)
    
    def _compress_list_content(self, content_list: List[str], source_agent: str) -> List[str]:
        """Compress list content for exam mode."""
        compressed_items = []
        
        for item in content_list:
            # Compress to key points
            compressed_item = self._extract_key_points(item)
            if compressed_item:
                compressed_items.append(compressed_item)
        
        return compressed_items
    
    def _compress_text_content(self, content: str, source_agent: str) -> str:
        """Compress text content for exam mode."""
        # Use LLM to compress the content
        prompt = f"""
        Rewrite the following content in exam mode - concise, bullet-point format.
        Focus on key concepts, definitions, and essential information.
        Use bullet points and keep it brief but comprehensive.
        
        Original Content:
        {content}
        
        Exam Mode Version (bullet points):
        """
        
        try:
            # Mock LLM call - replace with actual implementation
            compressed = self.llm_chain.call(prompt)
            return compressed.strip()
        except Exception as e:
            # Fallback: basic compression
            return self._basic_compression(content)
    
    def _simplify_language(self, text: str) -> str:
        """Basic language simplification."""
        # Simple replacements for common complex terms
        replacements = {
            'utilize': 'use',
            'facilitate': 'help',
            'implement': 'put into practice',
            'methodology': 'method',
            'paradigm': 'model',
            'synthesize': 'combine',
            'elucidate': 'explain',
            'comprehensive': 'complete',
            'fundamental': 'basic',
            'prerequisite': 'requirement'
        }
        
        simplified = text
        for complex_term, simple_term in replacements.items():
            simplified = simplified.replace(complex_term, simple_term)
        
        return simplified
    
    def _extract_key_points(self, text: str) -> str:
        """Extract key points from text for exam mode."""
        # Simple key point extraction
        key_indicators = ['key', 'important', 'essential', 'critical', 'main', 'primary', 'core']
        
        # If text contains key indicators, extract that part
        for indicator in key_indicators:
            if indicator in text.lower():
                # Find the sentence containing the key indicator
                sentences = text.split('.')
                for sentence in sentences:
                    if indicator in sentence.lower():
                        return sentence.strip() + '.'
        
        # If no key indicators, return the first sentence or first 100 chars
        if len(text) > 100:
            return text[:100].strip() + '...'
        return text
    
    def _basic_simplification(self, content: str) -> str:
        """Basic text simplification without LLM."""
        # Simple text processing for fallback
        sentences = content.split('.')
        simplified_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence:
                # Break long sentences
                if len(sentence) > 80:
                    words = sentence.split()
                    mid = len(words) // 2
                    part1 = ' '.join(words[:mid])
                    part2 = ' '.join(words[mid:])
                    simplified_sentences.extend([part1, part2])
                else:
                    simplified_sentences.append(sentence)
        
        return '. '.join(simplified_sentences) + '.'
    
    def _basic_compression(self, content: str) -> str:
        """Basic text compression without LLM."""
        # Simple compression for fallback
        sentences = content.split('.')
        key_sentences = []
        
        # Keep sentences with key words
        key_words = ['define', 'is', 'are', 'means', 'refers to', 'consists of', 'includes']
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and any(key_word in sentence.lower() for key_word in key_words):
                key_sentences.append(sentence)
        
        # If no key sentences found, take first few sentences
        if not key_sentences:
            key_sentences = sentences[:3]
        
        return '. '.join(key_sentences) + '.'
    
    def _preserve_citations(self, citations: List[str]) -> List[str]:
        """Preserve all citations without alteration."""
        # Never modify citations - return them exactly as received
        return citations.copy() if citations else []
    
    def _handle_missing_content(self) -> Dict[str, Any]:
        """Handle case when original content is missing."""
        return {
            "answer": "No content available to personalize. Please provide the original answer and citations.",
            "citations": [],
            "agent": "personalization",
            "finalized": False,
            "source_agent": "unknown"
        }
    
    def _handle_error(self, error: str, original_answer: Union[str, List[str]], 
                     original_citations: List[str], source_agent: str) -> Dict[str, Any]:
        """Handle errors during personalization."""
        return {
            "answer": f"Error during personalization: {error}. Returning original content unchanged.",
            "citations": original_citations,
            "agent": "personalization",
            "finalized": False,
            "source_agent": source_agent
        }
