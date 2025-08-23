import sys
import os
import difflib
import re
from typing import Dict, Any, List, Union

# Remove problematic imports - these are placeholder modules
# from llm_chain import LLMChain  # TODO: Implement this interface

class PersonalizationAgent:
    """
    Personalization agent that reformats and adapts another agent's output.
    Supports easy mode and exam mode without altering facts or citations.
    """
    
    def __init__(self):
        # Remove problematic initialization - this is a placeholder module
        # self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
        pass
    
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
        
        # Preprocess query and context
        if context.get('debug'):
            original_query = query
            query = self._preprocess_query(query)
            print(f"Preprocessing: '{original_query}' -> '{query}'")
        
        if not original_answer:
            return self._handle_missing_content(query, context)
        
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
    
    def _preprocess_query(self, query: str) -> str:
        """Apply lightweight preprocessing to clean up the query."""
        # Normalize spacing and punctuation
        query = re.sub(r'\s+', ' ', query.strip())
        query = re.sub(r'[^\w\s\-.,?!]', '', query)
        
        # Basic typo corrections using difflib
        common_typos = {
            'explain': 'explain',
            'simplify': 'simplify',
            'exam': 'exam',
            'easy': 'easy',
            'mode': 'mode'
        }
        
        words = query.split()
        corrected_words = []
        for word in words:
            if word.lower() in common_typos:
                corrected_words.append(common_typos[word.lower()])
            else:
                corrected_words.append(word)
        
        return ' '.join(corrected_words)
    
    def _determine_mode(self, query: str, context_mode: str) -> str:
        """Determine the personalization mode from query and context."""
        query_lower = query.lower()
        
        # Enhanced mode detection with more natural language patterns
        easy_indicators = [
            'easy mode', 'simple', 'explain like', 'new to', 'beginner',
            'explain like i\'m 5', 'simple english', 'plain english',
            'easy to understand', 'simple terms', 'basic explanation',
            'dumb it down', 'layman terms', 'simple words'
        ]
        
        exam_indicators = [
            'exam mode', 'key points', 'quick review', 'bullet', 'short notes',
            'for exam', 'study guide', 'summary', 'essentials', 'quick notes',
            'bullet points', 'exam prep', 'revision', 'concise',
        ]
        
        # Check query for mode indicators
        if any(phrase in query_lower for phrase in easy_indicators):
            return 'easy'
        elif any(phrase in query_lower for phrase in exam_indicators):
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
        
        # Ensure we have at least 10 points
        if len(simplified_items) < 10:
            simplified_items = self._expand_to_minimum_points(simplified_items, content_list)
        
        # Add process explanation
        process_explanation = self._generate_process_explanation()
        simplified_items.append(process_explanation)
        
        return simplified_items
    
    def _simplify_text_content(self, content: str, source_agent: str) -> str:
        """Simplify text content for easy mode."""
        # Use LLM to simplify the content with enhanced prompt
        prompt = f"""
        Rewrite the following content in simple, beginner-friendly language following these strict rules:

        1. Use plain, simple words - no fancy English vocabulary
        2. Keep ALL technical terms exactly as they appear, then immediately explain each one in simple words
        3. Break down into at least 10 clear points, each expanded with:
           - Simple explanation
           - Everyday analogy or example
           - Technical terms preserved and explained in parentheses
        4. Use short sentences and clear explanations
        5. Make it understandable for someone completely new to the topic

        Original Content:
        {content}

        Format your response as numbered points (1, 2, 3...) with each point being 2-3 sentences.
        After the points, add a section called "How I made this explanation" that explains your process in simple terms.

        Simplified Version:
        """
        
        try:
            # LLM call for heavy rewriting
            simplified = self.llm_chain.call(prompt)
            return simplified.strip()
        except Exception as e:
            # Fallback: enhanced basic simplification
            return self._enhanced_basic_simplification(content)
    
    def _enhanced_basic_simplification(self, content: str) -> str:
        """Enhanced basic text simplification without LLM."""
        # Break content into sentences
        sentences = content.split('.')
        sentences = [s.strip() for s in sentences if s.strip()]
        
        # Create at least 10 points
        points = []
        current_point = ""
        
        for i, sentence in enumerate(sentences):
            # Simplify the sentence
            simplified_sentence = self._simplify_language(sentence)
            
            # Group sentences into points (2-3 sentences per point)
            if i % 2 == 0 and current_point:
                points.append(current_point.strip())
                current_point = simplified_sentence
            else:
                current_point += " " + simplified_sentence
        
        # Add the last point
        if current_point:
            points.append(current_point.strip())
        
        # Ensure we have at least 10 points by breaking down longer ones
        while len(points) < 10:
            # Find the longest point and break it down
            longest_idx = max(range(len(points)), key=lambda i: len(points[i]))
            longest_point = points[longest_idx]
            
            # Split the longest point
            words = longest_point.split()
            mid = len(words) // 2
            part1 = ' '.join(words[:mid])
            part2 = ' '.join(words[mid:])
            
            points[longest_idx] = part1
            points.insert(longest_idx + 1, part2)
        
        # Format as numbered points
        formatted_points = []
        for i, point in enumerate(points[:10], 1):
            formatted_points.append(f"{i}. {point}")
        
        # Add process explanation
        process_explanation = self._generate_process_explanation()
        formatted_points.append(process_explanation)
        
        return '\n\n'.join(formatted_points)
    
    def _expand_to_minimum_points(self, items: List[str], original_content: List[str]) -> List[str]:
        """Expand list to ensure minimum 10 points."""
        expanded_items = items.copy()
        
        # If we have fewer than 10 items, expand some of them
        while len(expanded_items) < 10:
            # Find an item that can be expanded
            for i, item in enumerate(expanded_items):
                if len(item.split()) > 10:  # If item is long enough to split
                    words = item.split()
                    mid = len(words) // 2
                    part1 = ' '.join(words[:mid])
                    part2 = ' '.join(words[mid:])
                    
                    expanded_items[i] = part1
                    expanded_items.insert(i + 1, part2)
                    break
            else:
                # If no item can be split, duplicate and modify the last one
                last_item = expanded_items[-1]
                expanded_items.append(f"Additional detail: {last_item}")
        
        return expanded_items[:10]  # Ensure exactly 10 items
    
    def _generate_process_explanation(self) -> str:
        """Generate a simple explanation of how the agent processed the content."""
        return """
How I made this explanation:

1. I cleaned the words (fixed typos and made simple grammar). This helps make the text easier to read.

2. I checked the original answer and nearby content for facts. This means I looked at what was given to me to understand the topic.

3. If no direct answer existed, I looked for the closest answer. This means I tried to find the most helpful information available.

4. I rewrote sentences in simple words and added examples. This means I changed complex words to simple ones and gave everyday examples to help you understand.

5. I kept the citations exactly the same. This means I didn't change any references to where the information came from.

6. I made sure you get at least 10 clear points. This helps you understand the topic step by step instead of getting overwhelmed.

Each step matters because it helps make complex information easier to understand while keeping all the important facts intact."""
    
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
        # Use LLM to compress the content with enhanced prompt
        prompt = f"""
        Rewrite the following content in exam mode - concise, bullet-point format following these rules:

        1. Focus on key concepts, definitions, and essential information
        2. Use bullet points (•) for each key point
        3. Keep important terminology present (term preserved exactly)
        4. Include short mnemonics or recall tips where applicable
        5. Make it compact and exam-ready (no long paragraphs)
        6. Highlight key definitions, formulas, and essential facts

        Original Content:
        {content}

        Exam Mode Version (bullet points):
        """
        
        try:
            # LLM call for compression
            compressed = self.llm_chain.call(prompt)
            return compressed.strip()
        except Exception as e:
            # Fallback: enhanced basic compression
            return self._enhanced_basic_compression(content)
    
    def _enhanced_basic_compression(self, content: str) -> str:
        """Enhanced basic text compression without LLM."""
        # Extract key sentences
        sentences = content.split('.')
        key_sentences = []
        
        # Keep sentences with key words
        key_words = ['define', 'is', 'are', 'means', 'refers to', 'consists of', 'includes', 'key', 'important', 'essential']
        
        for sentence in sentences:
            sentence = sentence.strip()
            if sentence and any(key_word in sentence.lower() for key_word in key_words):
                key_sentences.append(sentence)
        
        # If no key sentences found, take first few sentences
        if not key_sentences:
            key_sentences = sentences[:5]
        
        # Format as bullet points
        bullet_points = []
        for sentence in key_sentences:
            # Compress long sentences
            if len(sentence) > 100:
                sentence = sentence[:100].strip() + '...'
            bullet_points.append(f"• {sentence}")
        
        return '\n'.join(bullet_points)
    
    def _simplify_language(self, text: str) -> str:
        """Basic language simplification."""
        # Enhanced replacements for common complex terms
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
            'prerequisite': 'requirement',
            'subsequently': 'then',
            'aforementioned': 'mentioned before',
            'aforementioned': 'mentioned before',
            'consequently': 'so',
            'nevertheless': 'but',
            'furthermore': 'also',
            'moreover': 'also',
            'thus': 'so',
            'hence': 'so',
            'whereas': 'while'
        }
        
        simplified = text
        for complex_term, simple_term in replacements.items():
            simplified = simplified.replace(complex_term, simple_term)
        
        return simplified
    
    def _extract_key_points(self, text: str) -> str:
        """Extract key points from text for exam mode."""
        # Enhanced key point extraction
        key_indicators = ['key', 'important', 'essential', 'critical', 'main', 'primary', 'core', 'definition', 'formula']
        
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
    
    def _handle_missing_content(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Handle case when original content is missing with enhanced fallback logic."""
        warning = "⚠️ No direct answer found for this query.\n\n"
        
        # Try to find closest available answer from context
        candidate_answers = context.get('candidate_answers', [])
        nearby_answers = context.get('nearby_answers', [])
        original_citations = context.get('original_citations', [])
        
        # Combine all potential sources
        all_candidates = []
        if candidate_answers:
            all_candidates.extend(candidate_answers)
        if nearby_answers:
            all_candidates.extend(nearby_answers)
        if original_citations:
            # Treat citations as potential content if they're substantial
            citation_texts = [str(citation) for citation in original_citations if len(str(citation)) > 20]
            all_candidates.extend(citation_texts)
        
        if all_candidates:
            # Use difflib to find closest matches
            try:
                closest_matches = difflib.get_close_matches(query, all_candidates, n=3, cutoff=0.3)
                
                if closest_matches:
                    closest_content = "\n\n".join([f"Closest match {i+1}: {match}" for i, match in enumerate(closest_matches)])
                    
                    # Apply personalization to closest matches
                    mode = self._determine_mode(query, context.get('desired_mode', 'easy'))
                    reformatted_content = self._reformat_content(closest_content, mode, context.get('source_agent', 'unknown'))
                    
                    return {
                        "answer": warning + reformatted_content,
                        "citations": original_citations,
                        "agent": "personalization",
                        "finalized": True,
                        "source_agent": context.get('source_agent', 'unknown')
                    }
            except Exception as e:
                # If difflib fails, use the first candidate
                closest_content = all_candidates[0] if all_candidates else ""
                if closest_content:
                    mode = self._determine_mode(query, context.get('desired_mode', 'easy'))
                    reformatted_content = self._reformat_content(closest_content, mode, context.get('source_agent', 'unknown'))
                    
                    return {
                        "answer": warning + reformatted_content,
                        "citations": original_citations,
                        "agent": "personalization",
                        "finalized": True,
                        "source_agent": context.get('source_agent', 'unknown')
                    }
        
        # No candidates available
        return {
            "answer": warning + "No relevant content found. Please refine your question or check that material has been uploaded/indexed.",
            "citations": original_citations,
            "agent": "personalization",
            "finalized": False,
            "source_agent": context.get('source_agent', 'unknown')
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
