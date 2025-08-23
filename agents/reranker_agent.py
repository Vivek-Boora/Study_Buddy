import sys
import os
from typing import Dict, Any, List

# Remove problematic imports - these are placeholder modules
# from llm_chain import LLMChain  # TODO: Implement this interface

class RerankerAgent:
    """
    Optional reranker agent that improves relevance of retrieved chunks.
    Can use LLM-assisted scoring or lightweight cross-encoding.
    """
    
    def __init__(self):
        # Remove problematic initialization - this is a placeholder module
        # self.llm_agent = LLMChain()  # TODO: Initialize with proper interface
        pass
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Rerank retrieved chunks to improve relevance.
        
        Args:
            query: User's original query
            context: Dict with retrieved_chunks list
            
        Returns:
            Dict with reranked chunks and reranking note
        """
        retrieved_chunks = context.get('retrieved_chunks', [])
        
        if not retrieved_chunks:
            return self._handle_no_chunks()
        
        try:
            # Rerank the chunks
            reranked_chunks = self._rerank_chunks(query, retrieved_chunks)
            
            # Add reranking note to citations
            citations = self._extract_citations(reranked_chunks)
            if citations:
                citations.append("reranked: yes")
            
            return {
                "answer": reranked_chunks,
                "citations": citations,
                "agent": "reranker"
            }
            
        except Exception as e:
            return self._handle_error(str(e), retrieved_chunks)
    
    def _rerank_chunks(self, query: str, chunks: List[Dict]) -> List[Dict]:
        """Rerank chunks based on relevance to query."""
        if len(chunks) <= 1:
            return chunks
        
        try:
            # Use LLM to score and rerank chunks
            scored_chunks = self._llm_score_chunks(query, chunks)
            
            # Sort by score (highest first)
            scored_chunks.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
            
            # Return chunks without scores
            reranked_chunks = []
            for chunk in scored_chunks:
                chunk_copy = chunk.copy()
                chunk_copy.pop('relevance_score', None)  # Remove score from output
                reranked_chunks.append(chunk_copy)
            
            return reranked_chunks
            
        except Exception as e:
            print(f"LLM reranking failed: {e}, using fallback")
            return self._fallback_rerank(query, chunks)
    
    def _llm_score_chunks(self, query: str, chunks: List[Dict]) -> List[Dict]:
        """Use LLM to score chunks for relevance."""
        scored_chunks = []
        
        for i, chunk in enumerate(chunks):
            content = chunk.get('content', '')
            metadata = chunk.get('metadata', {})
            
            # Create scoring prompt
            prompt = f"""
            Rate the relevance of the following content to the user's query.
            Give a score from 1-10 where:
            10 = Highly relevant, directly answers the query
            5 = Somewhat relevant, contains related information
            1 = Not relevant, off-topic
            
            User Query: {query}
            
            Content to Score:
            {content}
            
            Source: {metadata.get('filename', 'Unknown')}
            Unit: {metadata.get('unit', 'N/A')}
            Topic: {metadata.get('topic', 'N/A')}
            
            Relevance Score (1-10):
            """
            
            try:
                # Mock LLM call - replace with actual implementation
                response = self.llm_chain.call(prompt)
                
                # Extract score from response
                score = self._extract_score(response)
                
                # Add score to chunk
                chunk_with_score = chunk.copy()
                chunk_with_score['relevance_score'] = score
                scored_chunks.append(chunk_with_score)
                
            except Exception as e:
                print(f"Error scoring chunk {i}: {e}")
                # Default score for failed chunks
                chunk_with_score = chunk.copy()
                chunk_with_score['relevance_score'] = 5
                scored_chunks.append(chunk_with_score)
        
        return scored_chunks
    
    def _extract_score(self, response: str) -> int:
        """Extract numerical score from LLM response."""
        try:
            # Look for numbers in the response
            import re
            numbers = re.findall(r'\b\d+\b', response)
            if numbers:
                score = int(numbers[0])
                # Ensure score is in valid range
                return max(1, min(10, score))
        except:
            pass
        
        # Default score if extraction fails
        return 5
    
    def _fallback_rerank(self, query: str, chunks: List[Dict]) -> List[Dict]:
        """Fallback reranking using simple heuristics."""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scored_chunks = []
        
        for chunk in chunks:
            content = chunk.get('content', '').lower()
            metadata = chunk.get('metadata', {})
            
            # Simple scoring based on word overlap
            content_words = set(content.split())
            overlap = len(query_words.intersection(content_words))
            
            # Boost score for metadata matches
            if metadata.get('unit') and any(unit_word in query_lower for unit_word in ['unit', 'module']):
                overlap += 2
            if metadata.get('topic') and metadata.get('topic').lower() in query_lower:
                overlap += 3
            
            # Normalize score to 1-10 range
            score = min(10, max(1, overlap + 1))
            
            chunk_with_score = chunk.copy()
            chunk_with_score['relevance_score'] = score
            scored_chunks.append(chunk_with_score)
        
        # Sort by score
        scored_chunks.sort(key=lambda x: x.get('relevance_score', 0), reverse=True)
        
        # Return chunks without scores
        reranked_chunks = []
        for chunk in scored_chunks:
            chunk_copy = chunk.copy()
            chunk_copy.pop('relevance_score', None)
            reranked_chunks.append(chunk_copy)
        
        return reranked_chunks
    
    def _extract_citations(self, chunks: List[Dict]) -> List[str]:
        """Extract citations from reranked chunks."""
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
    
    def _handle_no_chunks(self) -> Dict[str, Any]:
        """Handle case when no chunks are provided."""
        return {
            "answer": [],
            "citations": [],
            "agent": "reranker"
        }
    
    def _handle_error(self, error: str, original_chunks: List[Dict]) -> Dict[str, Any]:
        """Handle errors during reranking."""
        return {
            "answer": original_chunks,  # Return original chunks unchanged
            "citations": self._extract_citations(original_chunks),
            "agent": "reranker"
        }
