import sys
import os
from typing import Dict, Any, List

# Import ChromaDB manager for RAG functionality
try:
    sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
    from chroma_manager import chroma_manager
except ImportError:
    try:
        from backend.chroma_manager import chroma_manager
    except ImportError:
        print("ChromaDB manager not available - RAG functionality will be limited")
        chroma_manager = None

# Import LLM chain for generating answers
try:
    from backend.llm_chain import simple_ai_agent
except ImportError:
    try:
        from llm_chain import simple_ai_agent
    except ImportError:
        print("LLM chain not available - using mock responses")
        simple_ai_agent = None

class AcademicAgent:
    """
    Enhanced AcademicAgent that provides authoritative Q&A over uploaded documents using RAG.
    Now includes 3-level depth explanations and proper ChromaDB integration for document retrieval.

# Remove problematic imports - these are placeholder modules
# from llm_chain import LLMChain  # TODO: Implement this interface
# from vector_store import VectorStore  # TODO: Implement this interface

class AcademicAgent:
    """
    Enhanced AcademicAgent that provides authoritative Q&A over syllabus and notes collections.
    Now includes 3-level depth explanations: Basic, Medium, and Advanced levels.
    Provides precise answers based on retrieved content with citations.
    """
    
    def __init__(self):
        # Remove problematic initializations - these are placeholder modules
        # self.llm_chain = LLMChain()  # TODO: Initialize with proper interface
        # self.vector_store = VectorStore()  # TODO: Initialize with proper interface
        self.default_top_k = 5
        self.max_context_chars = 6000
        
        # Depth level configurations
        self.depth_levels = {
            'basic': {
                'description': 'Beginner-Friendly',
                'style': 'simple words, analogies, everyday examples',
                'min_points': 10,
                'tone': 'teaching a child'
            },
            'medium': {
                'description': 'Intermediate Understanding',
                'style': 'step-by-step breakdown, basic formulas, practical examples',
                'min_points': 10,
                'tone': 'classroom explanation'
            },
            'advanced': {
                'description': 'Expert Detail',
                'style': 'deep technical, derivations, research applications',
                'min_points': 10,
                'tone': 'academic research level'
            }
        }
    
    def run(self, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate authoritative answer based on retrieved content from user's documents.
        
        Args:
            query: User's question
            context: Dict with source_collection, top_k, unit, module, topic, mode, username, rag_chunks
            
        Returns:
            Dict with answer (simple text by default, or 3-level if mode specified), citations, and agent fields
        """
        # Determine source collection and mode
        source_collection = context.get('source_collection', 'user_documents')

        Generate authoritative answer based on retrieved content with 3-level depth.
        
        Args:
            query: User's question
            context: Dict with source_collection, top_k, unit, module, topic, mode
            
        Returns:
            Dict with answer (3-level structured), citations, and agent fields
        """
        # Determine source collection
        source_collection = context.get('source_collection', 'notes_collection')
        top_k = context.get('top_k', self.default_top_k)
        unit = context.get('unit')
        module = context.get('module')
        topic = context.get('topic')
        mode = context.get('mode', 'simple')  # Default to simple mode
        username = context.get('username') or context.get('user_id')
        
        try:
            # Check if we have RAG chunks from the orchestrator
            if context.get("rag_enhanced") and context.get("rag_chunks"):
                # Use pre-retrieved chunks from orchestrator
                retrieved_chunks = context["rag_chunks"]
                print(f"Using {len(retrieved_chunks)} pre-retrieved RAG chunks")
            else:
                # Fallback: retrieve content manually if username is available
                if username and chroma_manager:
                    retrieved_chunks = self._retrieve_content_from_chroma(
                        query, username, source_collection, top_k, unit, module, topic
                    )
                else:
                    retrieved_chunks = []
                    print("No username or ChromaDB manager available for content retrieval")
            
            if not retrieved_chunks:
                return self._handle_no_content(query, source_collection, username)
        
        try:
            # Retrieve relevant chunks
            retrieved_chunks = self._retrieve_content(
                query, source_collection, top_k, unit, module, topic
            )
            
            if not retrieved_chunks:
                return self._handle_no_content(query, source_collection)
            
            # Prepare context for LLM
            context_text = self._prepare_context(retrieved_chunks)
            
            # Generate answer based on mode
            if mode in ['easy', 'medium', 'hard', 'exam']:
                # Generate 3-level answer for multilevel mode
                answer = self._generate_three_level_answer(query, context_text, context)
            else:
                # Generate simple text answer by default
                answer = self._generate_simple_answer(query, context_text, context)
            # Generate 3-level answer using Groq LLM
            answer = self._generate_three_level_answer(query, context_text, context)
            
            # Extract citations
            citations = self._extract_citations(retrieved_chunks)
            
            return {
                "answer": answer,
                "citations": citations,
                "agent": "academic",
                "rag_used": bool(retrieved_chunks),
                "chunks_retrieved": len(retrieved_chunks)

                "agent": "academic"
            }
            
        except Exception as e:
            return self._handle_error(query, str(e))
    
    def _retrieve_content_from_chroma(self, query: str, username: str, collection: str, top_k: int, 
                                     unit: str = None, module: str = None, topic: str = None) -> List[Dict]:
        """Retrieve content from user's ChromaDB collection."""
        try:
            if not chroma_manager:
                print("ChromaDB manager not available")
                return []
            
            # Query the user's collection
            rag_result = chroma_manager.query_user_collection(username, query, top_k=top_k)
            
            if not rag_result.get("success"):
                print(f"RAG query failed: {rag_result.get('message', 'Unknown error')}")
                return []
            
            results = rag_result.get("results", [])
            if not results:
                print("No results found in RAG query")
                return []
            
            # Convert to internal chunk format
            chunks = []
            for result in results:
                chunk = {
                    "content": result.get("content", ""),
                    "metadata": result.get("metadata", {}),
                    "similarity_score": result.get("similarity_score", 0),
                    "source_file": result.get("source_file", "Unknown")
                }
                chunks.append(chunk)
            
            # Filter by metadata if provided
            if unit or module or topic:
                filtered_chunks = []
                for chunk in chunks:
                    metadata = chunk.get('metadata', {})
                    if unit and metadata.get('unit') == unit:
                        filtered_chunks.append(chunk)
                    elif module and metadata.get('module') == module:
                        filtered_chunks.append(chunk)
                    elif topic and metadata.get('topic') == topic:
                        filtered_chunks.append(chunk)
                    elif not (unit or module or topic):
                        filtered_chunks.append(chunk)
                
                return filtered_chunks[:top_k]
            
            return chunks[:top_k]
            
        except Exception as e:
            print(f"ChromaDB retrieval error: {e}")

    def _retrieve_content(self, query: str, collection: str, top_k: int, 
                         unit: str = None, module: str = None, topic: str = None) -> List[Dict]:
        """Retrieve content from the specified collection."""
        # TODO: Implement actual retrieval using vector_store
        # This is a placeholder that assumes the interface exists
        try:
            # Mock retrieval - replace with actual implementation
            # retriever = self.vector_store.get_retriever(collection)
            # results = retriever.retrieve(query, top_k)
            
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
            source_file = chunk.get('source_file', 'Unknown')
            
            # Format chunk with metadata
            chunk_text = f"Content: {content}\n"
            chunk_text += f"Source: {source_file}"
            if metadata.get('page'):
                chunk_text += f" — p. {metadata['page']}"
            if metadata.get('unit'):
                chunk_text += f" (Unit {metadata['unit']})"
            elif metadata.get('module'):
                chunk_text += f" (Module {metadata['module']})"
            chunk_text += "\n\n"

            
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
    
    def _generate_three_level_answer(self, query: str, context: str, user_context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate 3-level depth answer using LLM with retrieved document context."""

        """Generate 3-level depth answer using Groq LLM."""
        
        # Build context information
        context_info = []
        if user_context.get('unit'):
            context_info.append(f"Unit {user_context['unit']}")
        if user_context.get('module'):
            context_info.append(f"Module {user_context['module']}")
        if user_context.get('topic'):
            context_info.append(f"topic '{user_context['topic']}'")
        
        context_str = " for " + ", ".join(context_info) if context_info else ""
        
        prompt = f"""
        You are an expert academic teacher. The user has asked to explain a concept in detail.
        
        User Question: {query}{context_str}
        

        Retrieved Content from User's Uploaded Documents:

        Retrieved Content from Database:
        {context}
        
        Your task is to provide a comprehensive 3-level explanation that progressively builds understanding.
        
        IMPORTANT INSTRUCTIONS:
        1. ALWAYS prioritize the retrieved content first - use it as your primary source
        2. If retrieved content is insufficient, add relevant external knowledge but clearly mark it
        3. Structure your response in exactly 3 levels as specified below
        4. Each level must have at least 10 detailed points
        5. Make each point fully explained, not just bullet phrases
        6. Base your answers primarily on the user's uploaded documents

        
        RESPONSE FORMAT:
        
        🔹 BASIC LEVEL (Beginner-Friendly):
        - Explain like teaching a child or someone completely new to the topic
        - Use simple words, analogies from everyday life, and real-world comparisons
        - Each point must be detailed and expanded with examples
        - Minimum 10 fully explained points
        - Base explanations on the retrieved document content

        
        🔹 MEDIUM LEVEL (Intermediate Understanding):
        - Provide step-by-step breakdown with more technical details
        - Include basic formulas, structured reasoning, and practical examples
        - Connect to classroom applications and real-world scenarios
        - Minimum 10 detailed points
        - Expand on concepts found in the documents

        
        🔹 ADVANCED LEVEL (Expert Detail):
        - Deep technical explanation using academic/theoretical knowledge
        - Include advanced examples, derivations, and research applications
        - Connect to current research, industry applications, and theoretical frameworks
        - Minimum 10 detailed points
        - Synthesize document content with advanced knowledge

        CONTENT PRIORITY:
        1. First: Use ALL relevant information from the retrieved content
        2. Second: If more depth needed, add general domain knowledge (mark as "General Knowledge:")
        3. Third: Ensure progressive learning from basic → intermediate → advanced
        
        Remember: This is about teaching step-by-step, not just dumping facts. Each level should build upon the previous one.
        
        Your response:
        """
        
        try:
            if simple_ai_agent:
                # Use the actual LLM
                response = simple_ai_agent(prompt)
                structured_answer = self._parse_three_level_response(response)
                return structured_answer
            else:
                # Fallback to mock response
                mock_response = self._generate_mock_three_level_response(query, context)
                structured_answer = self._parse_three_level_response(mock_response)
                return structured_answer
            
        except Exception as e:
            print(f"LLM error in three-level generation: {e}")

            # Mock LLM call - replace with actual implementation
            # response = self.llm_chain.call(prompt)
            
            # For now, return a mock response since LLM chain is not implemented
            mock_response = self._generate_mock_three_level_response(query, context)
            structured_answer = self._parse_three_level_response(mock_response)
            
            return structured_answer
            
        except Exception as e:
 
            return self._handle_llm_error(str(e))
    
    def _parse_three_level_response(self, llm_response: str) -> Dict[str, Any]:
        """Parse LLM response into structured 3-level format."""
        try:
            # Split response into sections
            sections = llm_response.split('🔹')
            
            structured_answer = {
                'basic_level': {
                    'title': 'Basic Level (Beginner-Friendly)',
                    'description': 'Simple explanations with analogies and everyday examples',
                    'points': []
                },
                'medium_level': {
                    'title': 'Medium Level (Intermediate Understanding)',
                    'description': 'Step-by-step breakdown with practical examples',
                    'points': []
                },
                'advanced_level': {
                    'title': 'Advanced Level (Expert Detail)',
                    'description': 'Deep technical explanation with research applications',
                    'points': []
                }
            }
            
            # Parse each section
            for section in sections:
                if 'BASIC LEVEL' in section or 'Basic Level' in section:
                    structured_answer['basic_level']['points'] = self._extract_points(section)
                elif 'MEDIUM LEVEL' in section or 'Medium Level' in section:
                    structured_answer['medium_level']['points'] = self._extract_points(section)
                elif 'ADVANCED LEVEL' in section or 'Advanced Level' in section:
                    structured_answer['advanced_level']['points'] = self._extract_points(section)
            
            return structured_answer
            
        except Exception as e:
            print(f"Error parsing three-level response: {e}")
            # Fallback to simple format
            return {
                'basic_level': {
                    'title': 'Basic Level',
                    'description': 'Beginner-friendly explanation',
                    'points': [llm_response[:500] + "..."]
                },
                'medium_level': {
                    'title': 'Medium Level',
                    'description': 'Intermediate explanation',
                    'points': ["Content parsing error. Please check the response format."]
                },
                'advanced_level': {
                    'title': 'Advanced Level',
                    'description': 'Expert-level explanation',
                    'points': ["Content parsing error. Please check the response format."]
                }
            }
    
    def _extract_points(self, section: str) -> List[str]:
        """Extract individual points from a section."""
        points = []
        
        # Split by common point indicators
        lines = section.split('\n')
        current_point = ""
        
        for line in lines:
            line = line.strip()
            
            # Skip empty lines and headers
            if not line or any(header in line.upper() for header in ['BASIC LEVEL', 'MEDIUM LEVEL', 'ADVANCED LEVEL', 'BEGINNER', 'INTERMEDIATE', 'EXPERT']):
                continue
            
            # Check if this is a new point (starts with dash, number, or bullet)
            if line.startswith(('-', '•', '*', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.')):
                # Save previous point if exists
                if current_point.strip():
                    points.append(current_point.strip())
                
                # Start new point
                current_point = line[1:].strip() if line[0] in '-•*' else line
            else:
                # Continue building current point
                if current_point:
                    current_point += " " + line
                else:
                    current_point = line
        
        # Add the last point
        if current_point.strip():
            points.append(current_point.strip())
        
        # Ensure minimum points and clean up
        cleaned_points = [point for point in points if len(point) > 10]
        
        # If we don't have enough points, split longer ones
        if len(cleaned_points) < 10:
            expanded_points = []
            for point in cleaned_points:
                if len(expanded_points) >= 10:
                    break
                
                # If point is very long, try to split it
                if len(point) > 200 and any(separator in point for separator in ['. ', '; ', ', ']):
                    parts = point.split('. ')
                    for part in parts:
                        part = part.strip()
                        if part and len(expanded_points) < 10:
                            expanded_points.append(part)
                else:
                    expanded_points.append(point)
            
            cleaned_points = expanded_points[:10]
        
        return cleaned_points[:10]  # Ensure maximum 10 points
    
    def _extract_citations(self, chunks: List[Dict]) -> List[str]:
        """Extract citations from retrieved chunks."""
        citations = []
        seen_sources = set()
        
        for chunk in chunks:
            metadata = chunk.get('metadata', {})
            source_file = chunk.get('source_file', 'Unknown')

            filename = metadata.get('filename', 'Unknown')

            page = metadata.get('page')
            unit = metadata.get('unit')
            module = metadata.get('module')
            
            # Create citation string
            citation = source_file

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
    
    def _generate_mock_three_level_response(self, query: str, context: str) -> str:
        """Generate a mock three-level response for testing purposes."""
        return f"""
🔹 BASIC LEVEL (Beginner-Friendly):
- This is a basic explanation of {query} using simple language and everyday examples
- The concept can be understood by anyone new to the topic
- We use analogies and real-world comparisons to make it clear
- Each point is explained in detail with practical examples
- The explanation builds from fundamental concepts
- We avoid technical jargon and focus on understanding
- Real-world applications help reinforce learning
- Step-by-step breakdown makes complex topics accessible
- Visual analogies aid comprehension
- Practice examples reinforce key concepts

🔹 MEDIUM LEVEL (Intermediate Understanding):
- This level provides more technical details about {query}
- Step-by-step breakdown includes formulas and structured reasoning
- Practical examples connect theory to real-world applications
- Classroom scenarios help apply the knowledge
- Technical terminology is introduced gradually
- Problem-solving approaches are demonstrated
- Connections between concepts are explored
- Advanced examples build on basic understanding
- Critical thinking skills are developed
- Application to various scenarios is shown

🔹 ADVANCED LEVEL (Expert Detail):
- Deep technical analysis of {query} using advanced concepts
- Theoretical frameworks and research applications are explored
- Current research trends and industry applications are discussed
- Advanced mathematical formulations are presented
- Cutting-edge developments in the field are covered
- Research methodologies and experimental approaches are explained
- Interdisciplinary connections are explored
- Future directions and emerging technologies are discussed
- Critical analysis of existing theories is provided
- Innovation opportunities and challenges are identified
"""
    
    def _handle_no_content(self, query: str, collection: str, username: str = None) -> Dict[str, Any]:
        """Handle case when no relevant content is found."""
        if username:
            return {
                "answer": f"I couldn't find specific information about '{query}' in your uploaded documents. This could mean:\n\n1. **No documents uploaded yet** - Try uploading some PDFs or DOCX files first\n2. **Query too specific** - Try rephrasing your question more generally\n3. **Documents don't contain this topic** - The content might not cover what you're asking about\n\n**What you can do:**\n• Upload relevant study materials\n• Ask a more general question\n• Check if your documents contain the topic you're interested in",
                "citations": [],
                "agent": "academic",
                "rag_used": False,
                "suggestion": "Upload relevant documents or rephrase your question"
            }
        else:
            return {
                "answer": f"No specific content found in {collection} for your question about '{query}'. Consider adding relevant course materials to get a more detailed answer.",
                "citations": [],
                "agent": "academic",
                "rag_used": False
            }
    def _handle_no_content(self, query: str, collection: str) -> Dict[str, Any]:
        """Handle case when no relevant content is found."""
        collection_name = collection.replace('_collection', '').replace('_', ' ')
        
        return {
            "answer": {
                'basic_level': {
                    'title': 'Basic Level (General Knowledge)',
                    'description': 'Basic explanation using general domain knowledge',
                    'points': [f"No specific content found in {collection_name}. This explanation uses general knowledge about the topic."]
                },
                'medium_level': {
                    'title': 'Medium Level (General Knowledge)',
                    'description': 'Intermediate explanation using general domain knowledge',
                    'points': ["Content not available in indexed materials. Consider adding relevant course materials."]
                },
                'advanced_level': {
                    'title': 'Advanced Level (General Knowledge)',
                    'description': 'Advanced explanation using general domain knowledge',
                    'points': ["For detailed technical information, please ensure relevant materials are indexed in the system."]
                }
            },
            "citations": [],
            "agent": "academic"
        }
    
    def _handle_error(self, query: str, error: str) -> Dict[str, Any]:
        """Handle errors during processing."""
        return {
            "answer": f"Sorry, I encountered an error while processing your question about '{query}': {error}. Please try again or rephrase your query.",
            "citations": [],
            "agent": "academic",
            "rag_used": False

            "answer": {
                'basic_level': {
                    'title': 'Error',
                    'description': 'Processing error occurred',
                    'points': [f"Sorry, I encountered an error while processing your question: {error}"]
                },
                'medium_level': {
                    'title': 'Error',
                    'description': 'Processing error occurred',
                    'points': ["Please try again or rephrase your query."]
                },
                'advanced_level': {
                    'title': 'Error',
                    'description': 'Processing error occurred',
                    'points': ["If the problem persists, check system configuration."]
                }
            },
            "citations": [],
            "agent": "academic"
        }
    
    def _handle_llm_error(self, error: str) -> Dict[str, Any]:
        """Handle LLM-specific errors."""
        return {
            "answer": f"Error generating detailed explanation: {error}. Please try again or contact support if the issue persists.",
            "citations": [],
            "agent": "academic",
            "rag_used": False
        }
    
    def _generate_simple_answer(self, query: str, context: str, user_context: Dict[str, Any]) -> str:
        """Generate simple text answer using LLM with retrieved document context."""
        
        # Build context information
        context_info = []
        if user_context.get('unit'):
            context_info.append(f"Unit {user_context['unit']}")
        if user_context.get('module'):
            context_info.append(f"Module {user_context['module']}")
        if user_context.get('topic'):
            context_info.append(f"topic '{user_context['topic']}'")
        
        context_str = " for " + ", ".join(context_info) if context_info else ""
        
        prompt = f"""
        You are an expert academic teacher. Answer the user's question clearly and concisely.
        
        User Question: {query}{context_str}
        
        Retrieved Content from User's Uploaded Documents:
        {context}
        
        INSTRUCTIONS:
        1. Provide a clear, direct answer to the question
        2. Use the retrieved content as your primary source
        3. If retrieved content is insufficient, add relevant knowledge but clearly mark it
        4. Keep the answer concise but comprehensive
        5. Use simple, clear language
        6. Include relevant examples when helpful
        7. Structure the answer logically
        8. Base your answer primarily on the user's uploaded documents
        
        Your response should be a single, well-structured paragraph or a few short paragraphs.
        Focus on answering the question directly without unnecessary complexity.
        
        Your answer:
        """
        
        try:
            if simple_ai_agent:
                # Use the actual LLM
                response = simple_ai_agent(prompt)
                return response
            else:
                # Fallback to mock response
                return self._generate_mock_simple_response(query, context)
            
        except Exception as e:
            return f"Sorry, I encountered an error while generating the answer: {str(e)}"
    
    def _generate_mock_simple_response(self, query: str, context: str) -> str:
        """Generate a mock simple response for testing."""
        return f"Based on your uploaded documents, here's what I found about '{query}': The content shows relevant details that address your query. This explanation provides a straightforward understanding of the topic using the information retrieved from your documents. If you need more specific details, try asking a more targeted question or upload additional relevant materials."

            "answer": {
                'basic_level': {
                    'title': 'LLM Error',
                    'description': 'Language model processing error',
                    'points': [f"Error generating detailed explanation: {error}"]
                },
                'medium_level': {
                    'title': 'LLM Error',
                    'description': 'Language model processing error',
                    'points': ["Please try again or contact support if the issue persists."]
                },
                'advanced_level': {
                    'title': 'LLM Error',
                    'description': 'Language model processing error',
                    'points': ["System may be experiencing temporary issues."]
                }
            },
            "citations": [],
            "agent": "academic"
        }
