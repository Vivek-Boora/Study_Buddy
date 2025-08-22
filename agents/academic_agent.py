import sys
import os
from typing import Dict, Any, List

# Add backend to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from llm_chain import LLMChain  # TODO: Implement this interface
from vector_store import VectorStore  # TODO: Implement this interface

class AcademicAgent:
    """
    Authoritative Q&A agent over syllabus and notes collections.
    Provides precise answers based on retrieved content with citations.
    """
    
    def __init__(self):
        self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
        self.vector_store = VectorStore()  # TODO: Initialize with proper interface
        self.default_top_k = 5
        self.max_context_chars = 6000
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate authoritative answer based on retrieved content.
        
        Args:
            query: User's question
            context: Dict with source_collection, top_k, unit, module, topic, mode
            
        Returns:
            Dict with answer, citations, and agent fields
        """
        # Determine source collection
        source_collection = context.get('source_collection', 'notes_collection')
        top_k = context.get('top_k', self.default_top_k)
        unit = context.get('unit')
        module = context.get('module')
        topic = context.get('topic')
        
        try:
            # Retrieve relevant chunks
            retrieved_chunks = self._retrieve_content(
                query, source_collection, top_k, unit, module, topic
            )
            
            if not retrieved_chunks:
                return self._handle_no_content(query, source_collection)
            
            # Prepare context for LLM
            context_text = self._prepare_context(retrieved_chunks)
            
            # Generate answer using Groq LLM
            answer = self._generate_answer(query, context_text, context)
            
            # Extract citations
            citations = self._extract_citations(retrieved_chunks)
            
            return {
                "answer": answer,
                "citations": citations,
                "agent": "academic"
            }
            
        except Exception as e:
            return self._handle_error(query, str(e))
    
    def _retrieve_content(self, query: str, collection: str, top_k: int, 
                         unit: str = None, module: str = None, topic: str = None) -> List[Dict]:
        """Retrieve content from the specified collection."""
        # TODO: Implement actual retrieval using vector_store
        # This is a placeholder that assumes the interface exists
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
        """Prepare context text for LLM from retrieved chunks."""
        context_parts = []
        total_chars = 0
        
        for chunk in chunks:
            content = chunk.get('content', '')
            metadata = chunk.get('metadata', {})
            
            # Format chunk with metadata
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
    
    def _generate_answer(self, query: str, context: str, user_context: Dict[str, Any]) -> str:
        """Generate answer using Groq LLM."""
        # TODO: Implement actual LLM call using llm_chain
        prompt = f"""
        Based on the following retrieved content, answer the user's question accurately and concisely.
        Only use information from the provided content. Do not add external knowledge.
        
        User Question: {query}
        
        Retrieved Content:
        {context}
        
        Instructions:
        1. Answer the question based ONLY on the retrieved content
        2. Be concise and clear
        3. If the content doesn't fully answer the question, say so
        4. Use bullet points for structured answers when appropriate
        5. Include key concepts and definitions from the content
        
        Answer:
        """
        
        try:
            # Mock LLM call - replace with actual implementation
            response = self.llm_chain.call(prompt)
            return response.strip()
        except Exception as e:
            return f"Error generating answer: {str(e)}"
    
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
    
    def _handle_no_content(self, query: str, collection: str) -> Dict[str, Any]:
        """Handle case when no relevant content is found."""
        collection_name = collection.replace('_collection', '').replace('_', ' ')
        
        return {
            "answer": f"No direct match found in the indexed {collection_name} material. Try refining your query with specific unit numbers, topic keywords, or check if the material has been indexed.",
            "citations": [],
            "agent": "academic"
        }
    
    def _handle_error(self, query: str, error: str) -> Dict[str, Any]:
        """Handle errors during processing."""
        return {
            "answer": f"Sorry, I encountered an error while processing your question. Please try again or rephrase your query.",
            "citations": [],
            "agent": "academic"
        }
