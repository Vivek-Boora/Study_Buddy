import sys
import os
import re
from typing import Dict, Any, List

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from llm_chain import LLMChain  # TODO: Implement this interface
from vector_store import VectorStore  # TODO: Implement this interface

class QuizAgent:
    """
    Quiz agent that surfaces practice questions from question banks and notes.
    Provides de-duplicated questions with citations.
    """
    
    def __init__(self):
        self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
        self.vector_store = VectorStore()  # TODO: Initialize with proper interface
        self.default_top_k = 10
        self.max_questions = 15
        
        # Question detection patterns
        self.question_patterns = [
            r'\?$',  # Ends with question mark
            r'^Q\.?\s*',  # Starts with Q.
            r'^Question\s*\d*',  # Starts with Question
            r'^\d+\.\s*',  # Starts with number and period
            r'\b(define|explain|compare|derive|calculate|solve|analyze|describe|list|identify)\b'
        ]
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate quiz questions based on retrieved content.
        
        Args:
            query: User's quiz request
            context: Dict with unit, module, topic, count, type
            
        Returns:
            Dict with answer (list of questions), citations, and agent fields
        """
        # Extract quiz parameters
        unit = context.get('unit')
        module = context.get('module')
        topic = context.get('topic')
        count = context.get('count', 10)
        question_type = context.get('type', 'mixed')
        
        try:
            # Retrieve questions from questions_collection first
            questions_chunks = self._retrieve_questions(
                query, 'questions_collection', count * 2, unit, module, topic
            )
            
            # If not enough questions, fall back to notes_collection
            if len(questions_chunks) < count:
                notes_chunks = self._retrieve_questions(
                    query, 'notes_collection', count * 2, unit, module, topic
                )
                questions_chunks.extend(notes_chunks)
            
            if not questions_chunks:
                return self._handle_no_questions(query, unit, module, topic)
            
            # Extract and process questions
            questions = self._extract_questions(questions_chunks, count, question_type)
            
            # Generate citations
            citations = self._extract_citations(questions_chunks)
            
            return {
                "answer": questions,
                "citations": citations,
                "agent": "quiz"
            }
            
        except Exception as e:
            return self._handle_error(query, str(e))
    
    def _retrieve_questions(self, query: str, collection: str, top_k: int,
                           unit: str = None, module: str = None, topic: str = None) -> List[Dict]:
        """Retrieve question-related content from the specified collection."""
        # TODO: Implement actual retrieval using vector_store
        try:
            # Mock retrieval - replace with actual implementation
            retriever = self.vector_store.get_retriever(collection)
            results = retriever.retrieve(query, top_k)
            
            # Filter by metadata if provided
            if unit or module or topic:
                filtered_results = []
                for result in results:
                    metadata = result.get('metadata', {})
                    if unit and metadata.get('unit') == unit:
                        filtered_results.append(result)
                    elif module and metadata.get('module') == module:
                        filtered_results.append(result)
                    elif topic and metadata.get('topic') == topic:
                        filtered_results.append(result)
                    elif not (unit or module or topic):
                        filtered_results.append(result)
                
                return filtered_results[:top_k]
            
            return results[:top_k]
            
        except Exception as e:
            print(f"Retrieval error: {e}")
            return []
    
    def _extract_questions(self, chunks: List[Dict], target_count: int, question_type: str) -> List[str]:
        """Extract and process questions from retrieved chunks."""
        questions = []
        seen_questions = set()
        
        for chunk in chunks:
            content = chunk.get('content', '')
            
            # Split content into potential questions
            potential_questions = self._split_into_questions(content)
            
            for question in potential_questions:
                if len(questions) >= target_count:
                    break
                
                # Clean and normalize question
                cleaned_question = self._clean_question(question)
                
                # Skip if too short or already seen
                if len(cleaned_question) < 10 or cleaned_question in seen_questions:
                    continue
                
                # Check if it matches the requested type
                if self._matches_question_type(cleaned_question, question_type):
                    questions.append(cleaned_question)
                    seen_questions.add(cleaned_question)
        
        # If we don't have enough questions, try to generate some from context
        if len(questions) < target_count:
            questions.extend(self._generate_additional_questions(chunks, target_count - len(questions)))
        
        return questions[:target_count]
    
    def _split_into_questions(self, content: str) -> List[str]:
        """Split content into potential questions."""
        # Split by common question separators
        separators = ['\n\n', '\n', '. ', '; ', '? ']
        
        for sep in separators:
            if sep in content:
                parts = content.split(sep)
                # Filter parts that look like questions
                questions = [part.strip() for part in parts if self._looks_like_question(part.strip())]
                if questions:
                    return questions
        
        # If no separators found, treat the whole content as one potential question
        return [content] if self._looks_like_question(content) else []
    
    def _looks_like_question(self, text: str) -> bool:
        """Check if text looks like a question."""
        text_lower = text.lower().strip()
        
        # Check for question patterns
        for pattern in self.question_patterns:
            if re.search(pattern, text_lower):
                return True
        
        # Check for question-like structure
        if len(text_lower) > 20 and any(word in text_lower for word in ['what', 'how', 'why', 'when', 'where', 'which']):
            return True
        
        return False
    
    def _clean_question(self, question: str) -> str:
        """Clean and normalize a question."""
        # Remove extra whitespace
        cleaned = ' '.join(question.split())
        
        # Ensure it ends with proper punctuation
        if not cleaned.endswith(('?', '.', ':')):
            cleaned += '.'
        
        # Capitalize first letter
        if cleaned and cleaned[0].islower():
            cleaned = cleaned[0].upper() + cleaned[1:]
        
        return cleaned
    
    def _matches_question_type(self, question: str, question_type: str) -> bool:
        """Check if question matches the requested type."""
        question_lower = question.lower()
        
        if question_type == 'mcq':
            # Look for multiple choice indicators
            return any(indicator in question_lower for indicator in ['a)', 'b)', 'c)', 'd)', 'a.', 'b.', 'c.', 'd.'])
        elif question_type == 'short':
            # Look for short answer indicators
            return any(indicator in question_lower for indicator in ['define', 'explain', 'describe', 'list'])
        elif question_type == 'long':
            # Look for long answer indicators
            return any(indicator in question_lower for indicator in ['analyze', 'compare', 'discuss', 'evaluate', 'derive'])
        else:
            # Mixed type - accept all
            return True
    
    def _generate_additional_questions(self, chunks: List[Dict], count: int) -> List[str]:
        """Generate additional questions from context if needed."""
        # TODO: Use LLM to generate questions from context
        try:
            context_text = self._prepare_context_for_generation(chunks)
            
            prompt = f"""
            Based on the following content, generate {count} additional study questions.
            Make them clear, concise, and relevant to the material.
            
            Content:
            {context_text}
            
            Generate {count} questions:
            """
            
            # Mock LLM call - replace with actual implementation
            response = self.llm_chain.call(prompt)
            
            # Parse response into questions
            lines = response.strip().split('\n')
            questions = []
            for line in lines:
                line = line.strip()
                if line and self._looks_like_question(line):
                    questions.append(self._clean_question(line))
                    if len(questions) >= count:
                        break
            
            return questions
            
        except Exception as e:
            print(f"Error generating additional questions: {e}")
            return []
    
    def _prepare_context_for_generation(self, chunks: List[Dict]) -> str:
        """Prepare context for question generation."""
        context_parts = []
        total_chars = 0
        max_chars = 4000  # Smaller context for generation
        
        for chunk in chunks:
            content = chunk.get('content', '')
            if total_chars + len(content) > max_chars:
                break
            context_parts.append(content)
            total_chars += len(content)
        
        return "\n\n".join(context_parts)
    
    def _extract_citations(self, chunks: List[Dict]) -> List[str]:
        """Extract citations from retrieved chunks."""
        citations = []
        seen_sources = set()
        
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            filename = metadata.get('filename', 'Unknown')
            page = metadata.get('page')
            unit = metadata.get('unit')
            module = metadata.get('module')
            
            # Create citation string
            citation = filename
            if page:
                citation += f" — p. {page}"
            if unit:
                citation += f" (Unit {unit})"
            elif module:
                citation += f" (Module {module})"
            
            # Avoid duplicate citations
            if citation not in seen_sources:
                citations.append(citation)
                seen_sources.add(citation)
            
            # Limit to 3 citations
            if len(citations) >= 3:
                break
        
        return citations
    
    def _handle_no_questions(self, query: str, unit: str, module: str, topic: str) -> Dict[str, Any]:
        """Handle case when no questions are found."""
        context_info = []
        if unit:
            context_info.append(f"Unit {unit}")
        if module:
            context_info.append(f"Module {module}")
        if topic:
            context_info.append(f"topic '{topic}'")
        
        context_str = " for " + ", ".join(context_info) if context_info else ""
        
        return {
            "answer": [f"No practice questions found{context_str}. Try asking about a different topic or check if question banks have been indexed for this material."],
            "citations": [],
            "agent": "quiz"
        }
    
    def _handle_error(self, query: str, error: str) -> Dict[str, Any]:
        """Handle errors during processing."""
        return {
            "answer": ["Sorry, I encountered an error while generating questions. Please try again or rephrase your request."],
            "citations": [],
            "agent": "quiz"
        }
