import sys
import os
from typing import Dict, Any, List

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from llm_chain import LLMChain  # TODO: Implement this interface
from vector_store import VectorStore  # TODO: Implement this interface

class SummarizerAgent:
    """
    Summarizer agent that produces crisp revision notes for units/modules/topics.
    Creates concise bullet points suitable for last-minute revision.
    """
    
    def __init__(self):
        self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
        self.vector_store = VectorStore()  # TODO: Initialize with proper interface
        self.default_top_k = 8
        self.default_max_bullets = 8
        self.max_context_chars = 6000
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate concise summary bullets for revision.
        
        Args:
            query: User's summarization request
            context: Dict with unit, module, topic, top_k, max_bullets
            
        Returns:
            Dict with answer (list of bullet points), citations, and agent fields
        """
        # Extract summarization parameters
        unit = context.get('unit')
        module = context.get('module')
        topic = context.get('topic')
        top_k = context.get('top_k', self.default_top_k)
        max_bullets = context.get('max_bullets', self.default_max_bullets)
        
        try:
            # Determine which collections to search
            collections_to_search = self._determine_collections(query, unit, module, topic)
            
            # Retrieve content from collections
            all_chunks = []
            for collection in collections_to_search:
                chunks = self._retrieve_content(
                    query, collection, top_k, unit, module, topic
                )
                all_chunks.extend(chunks)
            
            if not all_chunks:
                return self._handle_no_content(query, unit, module, topic)
            
            # Prepare context for summarization
            context_text = self._prepare_context(all_chunks)
            
            # Generate summary bullets using Groq LLM
            summary_bullets = self._generate_summary_bullets(
                query, context_text, max_bullets, unit, module, topic
            )
            
            # Extract citations
            citations = self._extract_citations(all_chunks)
            
            return {
                "answer": summary_bullets,
                "citations": citations,
                "agent": "summarizer"
            }
            
        except Exception as e:
            return self._handle_error(query, str(e))
    
    def _determine_collections(self, query: str, unit: str, module: str, topic: str) -> List[str]:
        """Determine which collections to search based on query and context."""
        query_lower = query.lower()
        
        # If query mentions syllabus, prioritize syllabus collection
        if any(word in query_lower for word in ['syllabus', 'curriculum', 'outcome', 'course']):
            return ['syllabus_collection', 'notes_collection']
        
        # If specific unit/module is mentioned, search both collections
        if unit or module:
            return ['syllabus_collection', 'notes_collection']
        
        # Default: search notes collection for conceptual depth
        return ['notes_collection']
    
    def _retrieve_content(self, query: str, collection: str, top_k: int,
                         unit: str = None, module: str = None, topic: str = None) -> List[Dict]:
        """Retrieve content from the specified collection."""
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
    
    def _prepare_context(self, chunks: List[Dict]) -> str:
        """Prepare context text for summarization."""
        context_parts = []
        total_chars = 0
        
        for chunk in chunks:
            content = chunk.get('content', '')
            metadata = chunk.get('metadata', {})
            
            # Format chunk with metadata for context
            chunk_text = f"Content: {content}\n"
            if metadata.get('filename'):
                chunk_text += f"Source: {metadata['filename']}"
                if metadata.get('page'):
                    chunk_text += f" — p. {metadata['page']}"
                if metadata.get('unit'):
                    chunk_text += f" (Unit {metadata['unit']})"
                elif metadata.get('module'):
                    chunk_text += f" (Module {metadata['module']})"
                chunk_text += "\n\n"
            
            # Check if adding this chunk would exceed context limit
            if total_chars + len(chunk_text) > self.max_context_chars:
                break
                
            context_parts.append(chunk_text)
            total_chars += len(chunk_text)
        
        return "".join(context_parts)
    
    def _generate_summary_bullets(self, query: str, context: str, max_bullets: int,
                                 unit: str = None, module: str = None, topic: str = None) -> List[str]:
        """Generate summary bullets using Groq LLM."""
        # Build context information
        context_info = []
        if unit:
            context_info.append(f"Unit {unit}")
        if module:
            context_info.append(f"Module {module}")
        if topic:
            context_info.append(f"topic '{topic}'")
        
        context_str = " for " + ", ".join(context_info) if context_info else ""
        
        prompt = f"""
        Create a concise summary{context_str} based on the following retrieved content.
        Generate exactly {max_bullets} bullet points that capture the key concepts, definitions, and important information.
        
        User Request: {query}
        
        Retrieved Content:
        {context}
        
        Instructions:
        1. Create exactly {max_bullets} bullet points
        2. Each bullet should be concise but informative (1-2 lines max)
        3. Focus on key concepts, definitions, formulas, and important facts
        4. Use clear, academic language
        5. Organize logically: start with definitions, then concepts, then applications
        6. Base everything ONLY on the provided content - do not add external knowledge
        7. If the content doesn't cover enough for {max_bullets} bullets, create fewer but don't invent content
        
        Summary Bullets:
        """
        
        try:
            # Mock LLM call - replace with actual implementation
            response = self.llm_chain.call(prompt)
            
            # Parse response into bullet points
            bullets = self._parse_bullet_points(response, max_bullets)
            
            return bullets
            
        except Exception as e:
            return [f"Error generating summary: {str(e)}"]
    
    def _parse_bullet_points(self, response: str, max_bullets: int) -> List[str]:
        """Parse LLM response into clean bullet points."""
        lines = response.strip().split('\n')
        bullets = []
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
            
            # Remove common bullet markers
            for marker in ['•', '-', '*', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.']:
                if line.startswith(marker):
                    line = line[len(marker):].strip()
                    break
            
            # Clean up the line
            if line and len(line) > 5:  # Minimum meaningful length
                bullets.append(line)
            
            # Stop at max bullets
            if len(bullets) >= max_bullets:
                break
        
        # If we don't have enough bullets, try to split longer lines
        if len(bullets) < max_bullets and bullets:
            expanded_bullets = []
            for bullet in bullets:
                if len(expanded_bullets) >= max_bullets:
                    break
                
                # If bullet is very long, try to split it
                if len(bullet) > 100 and ';' in bullet:
                    parts = bullet.split(';')
                    for part in parts:
                        part = part.strip()
                        if part and len(expanded_bullets) < max_bullets:
                            expanded_bullets.append(part)
                else:
                    expanded_bullets.append(bullet)
            
            bullets = expanded_bullets[:max_bullets]
        
        return bullets if bullets else ["No summary could be generated from the available content."]
    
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
    
    def _handle_no_content(self, query: str, unit: str, module: str, topic: str) -> Dict[str, Any]:
        """Handle case when no relevant content is found."""
        context_info = []
        if unit:
            context_info.append(f"Unit {unit}")
        if module:
            context_info.append(f"Module {module}")
        if topic:
            context_info.append(f"topic '{topic}'")
        
        context_str = " for " + ", ".join(context_info) if context_info else ""
        
        return {
            "answer": [f"No content found{context_str} to summarize. Try refining your query with specific unit numbers or topic keywords."],
            "citations": [],
            "agent": "summarizer"
        }
    
    def _handle_error(self, query: str, error: str) -> Dict[str, Any]:
        """Handle errors during processing."""
        return {
            "answer": ["Sorry, I encountered an error while generating the summary. Please try again or rephrase your request."],
            "citations": [],
            "agent": "summarizer"
        }
