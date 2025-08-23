

import sys
import os
from typing import Dict, Any, List, Union
from pathlib import Path

# Add agents to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'agents'))

try:
    from guardrail_agent import GuardrailAgent
    from academic_agent import AcademicAgent
    from personalization_agent import PersonalizationAgent
    from reranker_agent import RerankerAgent
except ImportError as e:
    print(f"Some agents not available: {e}")
    # Create mock agents for now
    class MockAgent:
        def run(self, query, context):
            return {"answer": "Agent not available", "citations": [], "agent": "mock"}
    
    GuardrailAgent = MockAgent
    AcademicAgent = MockAgent
    PersonalizationAgent = MockAgent
    RerankerAgent = MockAgent

# Import ChromaDB manager for RAG functionality
try:
    from .chroma_manager import chroma_manager
except ImportError:
    try:
        from chroma_manager import chroma_manager
    except ImportError:
        print("ChromaDB manager not available - RAG functionality will be limited")
        chroma_manager = None

class StudyBuddyOrchestrator:
    """
    Enhanced orchestrator that manages routing between agents and coordinates the RAG workflow.
    Now properly integrates with ChromaDB for document-based queries and automatic agent selection.

from guardrail_agent import GuardrailAgent
from academic_agent import AcademicAgent
from quiz_agent import QuizAgent
from summarizer_agent import SummarizerAgent
from personalization_agent import PersonalizationAgent
from reranker_agent import RerankerAgent

class StudyBuddyOrchestrator:
    """
    Central orchestrator that manages routing between agents and coordinates the workflow.
    Enhanced central orchestrator that manages routing between agents and coordinates the workflow.
    
    New Responsibilities:
    - Accept and process user input in three formats: text, PDF files, and image files
    - Preprocess text queries to correct typos and normalize casing
    - Extract text content from PDFs using PyMuPDF
    - Extract text content from images using OCR (pytesseract + PIL)
    - Maintain all existing routing and personalization logic
    - Handle enhanced 3-level responses from AcademicAgent
    
    Always calls GuardrailAgent first, then routes to specialized agents based on query content.
    """
    
    def __init__(self):
        self.guardrail_agent = GuardrailAgent()
        self.academic_agent = AcademicAgent()
        self.personalization_agent = PersonalizationAgent()
        self.reranker_agent = RerankerAgent()
        
        # Routing patterns for automatic agent selection
        self.syllabus_patterns = ['syllabus', 'unit', 'module', 'course outcomes', 'co', 'po', 'curriculum']
        self.document_patterns = ['document', 'pdf', 'upload', 'file', 'content', 'material', 'study', 'learn', 'explain', 'what is', 'how to', 'define', 'describe']
        self.general_patterns = ['hi', 'hello', 'help', 'joke', 'motivation', 'tips', 'advice']
        self.quiz_agent = QuizAgent()
        self.summarizer_agent = SummarizerAgent()
        self.personalization_agent = PersonalizationAgent()
        self.reranker_agent = RerankerAgent()
        
        # Routing patterns
        self.quiz_patterns = ['quiz', 'practice', 'questions', 'mcq', 'test me', 'exam prep']
        self.syllabus_patterns = ['syllabus', 'unit', 'module', 'course outcomes', 'co', 'po', 'curriculum']
        self.summary_patterns = ['summarize', 'summary', 'short notes', 'revise', 'revision']
        
        # Initialize preprocessing tools
        self._init_preprocessing_tools()
    
    def _init_preprocessing_tools(self):
        """Initialize preprocessing tools for text correction and extraction."""
        try:
            from spellchecker import SpellChecker
            self.spell_checker = SpellChecker()
            print("SpellChecker initialized successfully")
        except ImportError:
            print("pyspellchecker not available. Install with: pip install pyspellchecker")

            print("✅ SpellChecker initialized successfully")
        except ImportError:
            print("⚠️  pyspellchecker not available. Install with: pip install pyspellchecker")
            self.spell_checker = None
        
        try:
            import fitz  # PyMuPDF
            self.pdf_processor = fitz
            print("PyMuPDF initialized successfully")

            print("✅ PyMuPDF initialized successfully")
        except ImportError:
            try:
                import pdfplumber
                self.pdf_processor = pdfplumber
                print("pdfplumber initialized successfully")
            except ImportError:
                print("PDF processing not available. Install with: pip install PyMuPDF or pip install pdfplumber")

                print("✅ pdfplumber initialized successfully")
            except ImportError:
                print("⚠️  PDF processing not available. Install with: pip install PyMuPDF or pip install pdfplumber")
                self.pdf_processor = None
        
        try:
            import pytesseract
            from PIL import Image
            self.ocr_processor = pytesseract
            self.image_processor = Image
            print("OCR tools initialized successfully")
        except ImportError:
            print("OCR not available. Install with: pip install pytesseract Pillow")

            print("✅ OCR tools initialized successfully")
        except ImportError:
            print("⚠️  OCR not available. Install with: pip install pytesseract Pillow")
            self.ocr_processor = None
            self.image_processor = None
    
    def process_query(self, user_input: Union[str, Path, bytes], context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Enhanced main entry point for processing user queries with automatic RAG detection.
        
        Args:
            user_input: User's input in text, PDF, or image format
            context: Optional context dict with mode, unit, topic, username, etc.

        Enhanced main entry point for processing user queries.
        
        Args:
            user_input: User's input in one of three formats:
                - str: Direct text query
                - Path: Path to PDF or image file
                - bytes: Raw file content
            context: Optional context dict with mode, unit, topic, etc.
            
        Returns:
            Final response dict with answer, citations, and metadata
        """
        if context is None:
            context = {}
        
        routing_trace = []
        
        try:
            # Step 0: Determine input type and extract/clean text
            query_type, cleaned_query = self._process_input(user_input)
            routing_trace.append(f"input_processing({query_type})")
            
            if not cleaned_query:
                return self._handle_empty_query()
            
            # Step 1: Always call GuardrailAgent first
            routing_trace.append("guardrail")
            guardrail_result = self.guardrail_agent.run(cleaned_query, context)
            
            # Check if guardrail blocked the query
            if guardrail_result.get("answer") and "refused" in guardrail_result.get("answer", "").lower():
                return {
                    "answer": guardrail_result["answer"],
                    "citations": guardrail_result.get("citations", []),
                    "agent": guardrail_result.get("agent", "guardrail"),
                    "routing_trace": "→".join(routing_trace),
                    "finalized_by": "guardrail",

            if guardrail_result.get("answer"):
                # Guardrail returned a refusal message
                return {
                    "answer": guardrail_result["answer"],
                    "citations": guardrail_result["citations"],
                    "agent": guardrail_result["agent"],
                    "routing_trace": "→".join(routing_trace),
                    "finalized_by": None,
                    "input_type": query_type,
                    "original_query": str(user_input)[:100] + "..." if len(str(user_input)) > 100 else str(user_input)
                }
            
            # Step 2: Check if this is a document-related query that needs RAG
            username = context.get('username') or context.get('user_id')
            if username and self._is_document_query(cleaned_query):
                routing_trace.append("rag_detection")
                
                # Step 2a: Retrieve relevant content from user's ChromaDB collection
                rag_context = self._retrieve_rag_context(username, cleaned_query, context)
                if rag_context.get("has_relevant_content"):
                    routing_trace.append("rag_retrieval")
                    context.update(rag_context)
                    routing_trace.append("document_enhanced")
                else:
                    routing_trace.append("no_documents_found")
            
            # Step 3: Route to specialized agent with enhanced context
            specialized_agent, agent_context = self._route_to_agent(cleaned_query, context)
            routing_trace.append(specialized_agent)
            
            # Step 4: Execute specialized agent
            agent_result = self._execute_agent(specialized_agent, cleaned_query, agent_context)
            
            # Step 5: Apply personalization if requested

            # Step 2: Route to specialized agent
            specialized_agent, agent_context = self._route_to_agent(cleaned_query, context)
            routing_trace.append(specialized_agent)
            
            # Step 3: Execute specialized agent
            agent_result = self._execute_agent(specialized_agent, cleaned_query, agent_context)
            
            # Step 4: Apply personalization if requested
            if self._should_apply_personalization(context):
                routing_trace.append("personalization")
                final_result = self._apply_personalization(agent_result, context)
            else:
                final_result = agent_result
            
            # Step 6: Build final response
            # Step 5: Build final response
            return self._build_final_response(final_result, routing_trace, context, query_type, user_input)
            
        except Exception as e:
            return self._handle_orchestrator_error(str(e), routing_trace, query_type if 'query_type' in locals() else 'unknown')
    
    def _is_document_query(self, query: str) -> bool:
        """Determine if a query is likely about uploaded documents."""
        query_lower = query.lower()
        
        # Check for document-related patterns
        if any(pattern in query_lower for pattern in self.document_patterns):
            return True
        
        # Check for question words that suggest document content
        question_words = ['what', 'how', 'why', 'when', 'where', 'which', 'who']
        if any(word in query_lower for word in question_words):
            return True
        
        # Check for academic/specific content patterns
        if any(pattern in query_lower for pattern in self.syllabus_patterns):
            return True
        
        return False
    
    def _retrieve_rag_context(self, username: str, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Retrieve relevant content from user's ChromaDB collection for RAG enhancement."""
        if not chroma_manager:
            return {"has_relevant_content": False, "message": "ChromaDB not available"}
        
        try:
            # Query the user's collection
            rag_result = chroma_manager.query_user_collection(username, query, top_k=5)
            
            if not rag_result.get("success"):
                return {"has_relevant_content": False, "message": f"RAG query failed: {rag_result.get('message', 'Unknown error')}"}
            
            results = rag_result.get("results", [])
            if not results:
                return {"has_relevant_content": False, "message": "No relevant documents found"}
            
            # Extract and format relevant content
            relevant_chunks = []
            for result in results:
                chunk = {
                    "content": result.get("content", ""),
                    "metadata": result.get("metadata", {}),
                    "similarity_score": result.get("similarity_score", 0),
                    "source_file": result.get("source_file", "Unknown")
                }
                relevant_chunks.append(chunk)
            
            # Build enhanced context
            enhanced_context = {
                "has_relevant_content": True,
                "rag_chunks": relevant_chunks,
                "rag_sources": [chunk["source_file"] for chunk in relevant_chunks],
                "rag_total_chunks": len(relevant_chunks),
                "rag_query": query,
                "rag_enhanced": True
            }
            
            # Add top chunks to context for agent processing
            if relevant_chunks:
                top_chunks = relevant_chunks[:3]  # Top 3 most relevant chunks
                enhanced_context["top_chunks"] = top_chunks
                enhanced_context["primary_source"] = top_chunks[0]["source_file"]
            
            return enhanced_context
            
        except Exception as e:
            print(f"RAG context retrieval error: {e}")
            return {"has_relevant_content": False, "message": f"RAG error: {str(e)}"}
    
    def _process_input(self, user_input: Union[str, Path, bytes]) -> tuple:
        """
        Process user input and determine its type, then extract/clean text accordingly.
        
        Returns:
            Tuple of (input_type, cleaned_text)
        """
        try:
            # Handle string input (direct text)
            if isinstance(user_input, str):
                print(f"Processing text input: {user_input[:50]}...")

                print(f"📝 Processing text input: {user_input[:50]}...")
                cleaned_text = self._preprocess_query(user_input)
                return "text", cleaned_text
            
            # Handle Path input (file path)
            elif isinstance(user_input, Path):
                file_path = str(user_input)
                file_extension = user_input.suffix.lower()
                
                if file_extension == '.pdf':
                    print(f"Processing PDF file: {file_path}")

                    print(f"📄 Processing PDF file: {file_path}")
                    extracted_text = self._extract_text_from_pdf(file_path)
                    if extracted_text:
                        cleaned_text = self._preprocess_query(extracted_text)
                        return "pdf", cleaned_text
                    else:
                        print("Failed to extract text from PDF")
                        return "pdf", ""
                
                elif file_extension in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                    print(f"Processing image file: {file_path}")

                        print("❌ Failed to extract text from PDF")
                        return "pdf", ""
                
                elif file_extension in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                    print(f"🖼️  Processing image file: {file_path}")
                    extracted_text = self._extract_text_from_image(file_path)
                    if extracted_text:
                        cleaned_text = self._preprocess_query(extracted_text)
                        return "image", cleaned_text
                    else:
                        print("Failed to extract text from image")
                        return "image", ""
                
                else:
                    print(f"Unsupported file type: {file_extension}")
                        print("❌ Failed to extract text from image")
                        return "image", ""
                
                else:
                    print(f"⚠️  Unsupported file type: {file_extension}")
                    return "unsupported", ""
            
            # Handle bytes input (raw file content)
            elif isinstance(user_input, bytes):
                print("🔍 Processing raw file content (assuming PDF)")
                try:
                    # Try to process as PDF
                    extracted_text = self._extract_text_from_bytes(user_input)
                    if extracted_text:
                        cleaned_text = self._preprocess_query(extracted_text)
                        return "pdf_bytes", cleaned_text
                    else:
                        return "pdf_bytes", ""
                except Exception as e:
                    print(f"❌ Failed to process bytes as PDF: {e}")
                    return "pdf_bytes", ""
            
            else:
                print(f"Unsupported input type: {type(user_input)}")

                    print(f"❌ Failed to process raw file content: {e}")
                    return "pdf_bytes", ""
            
            else:
                print(f"⚠️  Unsupported input type: {type(user_input)}")
                return "unsupported", ""
                
        except Exception as e:
            print(f"❌ Error processing input: {e}")
            return "error", ""
    
    def _preprocess_query(self, query: str) -> str:
        """Preprocess and clean the query text."""
        if not query or not isinstance(query, str):
            return ""
        
        # Basic cleaning
        cleaned = query.strip()
        
        # Spell checking if available
        if self.spell_checker:
            try:
                words = cleaned.split()
                corrected_words = []
                for word in words:
                    # Only correct if it's likely a misspelling
                    if word.lower() not in self.spell_checker:
                        correction = self.spell_checker.correction(word)
                        if correction:
                            corrected_words.append(correction)
                        else:
                            corrected_words.append(word)
                    else:
                        corrected_words.append(word)
                cleaned = " ".join(corrected_words)
            except Exception as e:
                print(f"Spell check failed: {e}")
        
        # Normalize casing for better processing
        cleaned = cleaned.lower()
        
        return cleaned
    
    def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file."""
        try:
            if self.pdf_processor:
                if hasattr(self.pdf_processor, 'open'):  # PyMuPDF
                    doc = self.pdf_processor.open(file_path)
                    text = ""
                    for page in doc:
                        text += page.get_text()
                    doc.close()
                    return text
                elif hasattr(self.pdf_processor, 'open'):  # pdfplumber
                    with self.pdf_processor.open(file_path) as pdf:
                        text = ""
                        for page in pdf.pages:
                            text += page.extract_text() or ""
                        return text
            return ""
        except Exception as e:
            print(f"❌ PDF text extraction failed: {e}")
            return ""
    
    def _extract_text_from_image(self, file_path: str) -> str:
        """Extract text from image using OCR."""
        try:
            if self.ocr_processor and self.image_processor:
                image = self.image_processor.open(file_path)
                text = self.ocr_processor.image_to_string(image)
                image.close()
                return text
            return ""
        except Exception as e:
            print(f"❌ OCR text extraction failed: {e}")
            return ""
    
    def _extract_text_from_bytes(self, file_bytes: bytes) -> str:
        """Extract text from PDF bytes."""
        try:
            if self.pdf_processor and hasattr(self.pdf_processor, 'open'):
                # Create temporary file and process
                import tempfile
                with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                    tmp_file.write(file_bytes)
                    tmp_file_path = tmp_file.name
                
                text = self._extract_text_from_pdf(tmp_file_path)
                
                # Clean up
                try:
                    os.unlink(tmp_file_path)
                except:
                    pass
                
                return text
            return ""
        except Exception as e:
            print(f"❌ Bytes to text extraction failed: {e}")
            return ""
    
    def _route_to_agent(self, query: str, context: Dict[str, Any]) -> tuple:
        """Enhanced routing that automatically selects the best agent based on query content and context."""
        query_lower = query.lower()
        
        # Check for RAG-enhanced queries first
        if context.get("rag_enhanced") and context.get("has_relevant_content"):
            # If we have relevant document content, route to academic agent for detailed answers
            return "academic", self._build_document_context(context)
        
        # Check for specific patterns
        if any(pattern in query_lower for pattern in self.syllabus_patterns):
            return "academic", self._build_syllabus_context(context)
        elif "quiz" in query_lower or "question" in query_lower or "test" in query_lower:
            return "quiz", self._build_quiz_context(context)
        elif "summarize" in query_lower or "summary" in query_lower:
            return "summarizer", self._build_summary_context(context)
        elif any(pattern in query_lower for pattern in self.general_patterns):
            return "general", self._build_general_context(context)
        else:
            # Default to academic agent for general queries
            return "academic", context
    
    def _build_document_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build enhanced context for document-based queries."""
        doc_context = context.copy()
        
        # Add RAG-specific context
        if context.get("rag_chunks"):
            doc_context["source_collection"] = "user_documents"
            doc_context["retrieved_chunks"] = context["rag_chunks"]
            doc_context["document_sources"] = context.get("rag_sources", [])
            doc_context["has_document_context"] = True
        
        return doc_context
        """
        Preprocess text query to normalize casing and correct typos.
        
        Args:
            query: Raw text query
            
        Returns:
            Cleaned and corrected query
        """
        if not query or not self.spell_checker:
            return query
        
        # Normalize casing
        normalized_query = query.lower().strip()
        
        # Split into words for spell checking
        words = normalized_query.split()
        corrected_words = []
        
        for word in words:
            # Skip very short words and numbers
            if len(word) <= 2 or word.isdigit():
                corrected_words.append(word)
                continue
            
            # Check if word is misspelled
            if word not in self.spell_checker:
                # Get correction
                correction = self.spell_checker.correction(word)
                if correction and correction != word:
                    print(f"🔤 Spell correction: '{word}' → '{correction}'")
                    corrected_words.append(correction)
                else:
                    corrected_words.append(word)
            else:
                corrected_words.append(word)
        
        corrected_query = ' '.join(corrected_words)
        
        # Show before/after if there were corrections
        if corrected_query != query.lower():
            print(f"📝 Query preprocessing:")
            print(f"   Before: {query}")
            print(f"   After:  {corrected_query}")
        
        return corrected_query
    
    def _extract_text_from_pdf(self, file_path: str) -> str:
        """
        Extract text content from PDF file using PyMuPDF or pdfplumber.
        
        Args:
            file_path: Path to PDF file
            
        Returns:
            Extracted text content
        """
        if not self.pdf_processor:
            print("❌ PDF processor not available")
            return ""
        
        try:
            if hasattr(self.pdf_processor, 'open'):  # PyMuPDF
                doc = self.pdf_processor.open(file_path)
                text_content = []
                
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text_content.append(page.get_text())
                
                doc.close()
                extracted_text = '\n'.join(text_content)
                
            elif hasattr(self.pdf_processor, 'open'):  # pdfplumber
                with self.pdf_processor.open(file_path) as pdf:
                    text_content = []
                    for page in pdf.pages:
                        text_content.append(page.extract_text() or "")
                    extracted_text = '\n'.join(text_content)
            
            else:
                print("❌ Unknown PDF processor type")
                return ""
            
            print(f"📄 Extracted {len(extracted_text)} characters from PDF")
            return extracted_text
            
        except Exception as e:
            print(f"❌ Error extracting text from PDF: {e}")
            return ""
    
    def _extract_text_from_image(self, file_path: str) -> str:
        """
        Extract text content from image file using OCR (pytesseract + PIL).
        
        Args:
            file_path: Path to image file
            
        Returns:
            Extracted text content
        """
        if not self.ocr_processor or not self.image_processor:
            print("❌ OCR tools not available")
            return ""
        
        try:
            # Open image
            image = self.image_processor.open(file_path)
            
            # Extract text using OCR
            extracted_text = self.ocr_processor.image_to_string(image)
            
            # Clean up
            image.close()
            
            print(f"🖼️  Extracted {len(extracted_text)} characters from image")
            return extracted_text.strip()
            
        except Exception as e:
            print(f"❌ Error extracting text from image: {e}")
            return ""
    
    def _extract_text_from_bytes(self, file_content: bytes) -> str:
        """
        Extract text from raw file bytes (assumes PDF format).
        
        Args:
            file_content: Raw file bytes
            
        Returns:
            Extracted text content
        """
        if not self.pdf_processor:
            print("❌ PDF processor not available")
            return ""
        
        try:
            if hasattr(self.pdf_processor, 'open'):  # PyMuPDF
                doc = self.pdf_processor.open(stream=file_content, filetype="pdf")
                text_content = []
                
                for page_num in range(len(doc)):
                    page = doc.load_page(page_num)
                    text_content.append(page.get_text())
                
                doc.close()
                extracted_text = '\n'.join(text_content)
                
            else:
                print("❌ PDF processor doesn't support bytes input")
                return ""
            
            print(f"📄 Extracted {len(extracted_text)} characters from PDF bytes")
            return extracted_text
            
        except Exception as e:
            print(f"❌ Error extracting text from PDF bytes: {e}")
            return ""
    
    def _handle_empty_query(self) -> Dict[str, Any]:
        """Handle case when no text could be extracted from input."""
        return {
            "answer": "No text content could be extracted from your input. Please ensure the file is readable or try typing your question directly.",
            "citations": [],
            "agent": "orchestrator",
            "routing_trace": "input_processing(empty)",
            "finalized_by": None
        }
    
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
    
    def _build_general_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Build context for general queries."""
        general_context = context.copy()
        general_context['query_type'] = 'general'
        return general_context
    
    def _execute_agent(self, agent_name: str, query: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the specified agent with enhanced context."""
        try:
            if agent_name == "quiz":
                # For now, route quiz requests to academic agent
                return self.academic_agent.run(query, context)
            elif agent_name == "academic":
                return self.academic_agent.run(query, context)
            elif agent_name == "summarizer":
                # For now, route summarizer requests to academic agent
                return self.academic_agent.run(query, context)
            elif agent_name == "general":
                # Route general queries to academic agent with simple mode
                general_context = context.copy()
                general_context["mode"] = "simple"
                return self.academic_agent.run(query, general_context)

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
        return mode in ['easy', 'medium', 'exam']

        return mode in ['easy', 'easy', 'exam']
 
    
    def _apply_personalization(self, agent_result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Apply personalization to the agent result."""
        try:
            # Check if this is a 3-level response from AcademicAgent
            if self._is_three_level_response(agent_result.get('answer')):
                return self._personalize_three_level_response(agent_result, context)
            else:
                # Standard personalization for other agents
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
    
    def _is_three_level_response(self, answer: Any) -> bool:
        """Check if the answer is a 3-level structured response."""
        if not isinstance(answer, dict):
            return False
        
        required_keys = ['basic_level', 'medium_level', 'advanced_level']
        return all(key in answer for key in required_keys)
    
    def _personalize_three_level_response(self, agent_result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Apply personalization to 3-level responses."""
        try:
            mode = context.get('mode', 'easy').lower()
            original_answer = agent_result.get('answer', {})
            
            if mode == 'easy':
                # For easy mode, emphasize basic level and simplify others
                personalized_answer = {
                    'basic_level': original_answer.get('basic_level', {}),
                    'medium_level': {
                        'title': 'Medium Level (Simplified)',
                        'description': 'Intermediate concepts explained simply',
                        'content': 'This level provides a bridge between basic and advanced concepts.'
                    },
                    'advanced_level': {
                        'title': 'Advanced Level (Overview)',
                        'description': 'Advanced concepts for future reference',
                        'content': 'Advanced topics are covered in more detail in specialized courses.'
                    }
                }
            elif mode == 'exam':
                # For exam mode, emphasize all levels equally
                personalized_answer = original_answer
            else:
                # Default to original response
                personalized_answer = original_answer
            
            return {
                **agent_result,
                'answer': personalized_answer,
                'personalized': True,
                'mode': mode
            }
            
        except Exception as e:
            print(f"Three-level personalization error: {e}")

                        'points': [f"Simplified: {point}" for point in original_answer.get('medium_level', {}).get('points', [])]
                    },
                    'advanced_level': {
                        'title': 'Advanced Level (Key Points Only)',
                        'description': 'Essential advanced concepts only',
                        'points': [f"Key point: {point}" for point in original_answer.get('advanced_level', {}).get('points', [])[:5]]
                    }
                }
            elif mode == 'exam':
                # For exam mode, emphasize advanced level and condense others
                personalized_answer = {
                    'basic_level': {
                        'title': 'Basic Level (Quick Review)',
                        'description': 'Essential basics for quick recall',
                        'points': [f"Essential: {point}" for point in original_answer.get('basic_level', {}).get('points', [])[:5]]
                    },
                    'medium_level': {
                        'title': 'Medium Level (Core Concepts)',
                        'description': 'Core concepts for exam preparation',
                        'points': [f"Core: {point}" for point in original_answer.get('medium_level', {}).get('points', [])[:7]]
                    },
                    'advanced_level': original_answer.get('advanced_level', {})
                }
            else:
                # Default mode - return as is
                personalized_answer = original_answer
            
            return {
                "answer": personalized_answer,
                "citations": agent_result.get('citations', []),
                "agent": "personalization",
                "finalized": True,
                "source_agent": agent_result.get('agent', 'unknown')
            }
            
        except Exception as e:
            print(f"Error personalizing 3-level response: {e}")
            return agent_result
    
    def _build_final_response(self, final_result: Dict[str, Any], routing_trace: List[str], 
                            context: Dict[str, Any], input_type: str, original_input: Any) -> Dict[str, Any]:
        """Build the final response with all metadata including RAG information."""
        response = {
            "answer": final_result.get("answer", "No answer generated"),
            "citations": final_result.get("citations", []),
            "agent": final_result.get("agent", "unknown"),
            "routing_trace": "→".join(routing_trace),
            "input_type": input_type,
            "original_query": str(original_input)[:100] + "..." if len(str(original_input)) > 100 else str(original_input),
            "context_used": context,
            "timestamp": str(Path().cwd() / "timestamp.txt")  # Placeholder for actual timestamp
        }
        
        # Add RAG information if used
        if context.get("rag_enhanced"):
            response["rag_used"] = True
            response["rag_sources"] = context.get("rag_sources", [])
            response["rag_chunks_retrieved"] = context.get("rag_total_chunks", 0)
            response["primary_source"] = context.get("primary_source", "Unknown")
        else:
            response["rag_used"] = False
        
        # Add personalization info if applied
        if final_result.get("personalized"):
            response["personalized"] = True
            response["personalization_mode"] = context.get('mode', 'unknown')
            response["finalized_by"] = "personalization"
        else:
            response["finalized_by"] = None
        
        return response
    
    def _handle_empty_query(self) -> Dict[str, Any]:
        """Handle empty or invalid queries."""
        return {
            "answer": "Please provide a valid question or input to process.",
            "citations": [],
            "agent": "orchestrator",
            "routing_trace": "empty_query",
            "finalized_by": "orchestrator",
            "input_type": "empty",
            "original_query": ""
        }

        """Build the final response with all metadata."""
        response = {
            "answer": final_result.get("answer"),
            "citations": final_result.get("citations", []),
            "agent": final_result.get("agent"),
            "routing_trace": "→".join(routing_trace),
            "input_type": input_type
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
                "routing_decisions": routing_trace,
                "input_processing": {
                    "type": input_type,
                    "original_input": str(original_input)[:100] + "..." if len(str(original_input)) > 100 else str(original_input)
                },
                "response_structure": self._get_response_structure_info(final_result.get("answer"))
            }
        
        return response
    
    def _get_response_structure_info(self, answer: Any) -> str:
        """Get information about the response structure."""
        if self._is_three_level_response(answer):
            return "3-level structured response (Basic, Medium, Advanced)"
        elif isinstance(answer, list):
            return f"List response with {len(answer)} items"
        elif isinstance(answer, str):
            return f"Text response with {len(answer)} characters"
        else:
            return f"Unknown response type: {type(answer)}"
    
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
    
    def _handle_orchestrator_error(self, error: str, routing_trace: List[str], input_type: str) -> Dict[str, Any]:
        """Handle errors in the orchestrator."""
        return {
            "answer": f"Sorry, I encountered an error while processing your request: {error}. Please try again.",
            "citations": [],
            "agent": "orchestrator",
            "routing_trace": "→".join(routing_trace),
            "finalized_by": None,
            "input_type": input_type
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
            "syllabus_patterns": self.syllabus_patterns,
            "document_patterns": self.document_patterns,
            "general_patterns": self.general_patterns

            "quiz_patterns": self.quiz_patterns,
            "syllabus_patterns": self.syllabus_patterns,
            "summary_patterns": self.summary_patterns
        }
    
    def get_preprocessing_status(self) -> Dict[str, bool]:
        """Get status of preprocessing tools."""
        return {
            "spell_checker": self.spell_checker is not None,
            "pdf_processor": self.pdf_processor is not None,
            "ocr_processor": self.ocr_processor is not None
        }
    
    def get_rag_status(self) -> Dict[str, bool]:
        """Get status of RAG functionality."""
        return {
            "chroma_manager_available": chroma_manager is not None,
            "rag_functionality": chroma_manager is not None
        }


# Convenience function for easy access
def process_study_query(user_input: Union[str, Path, bytes], context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Enhanced convenience function to process a study query with automatic RAG detection.
    
    Args:
        user_input: User's input in text, PDF, or image format
        context: Optional context dict with username/user_id for RAG functionality
        
    Returns:
        Processed response from the orchestrator with RAG enhancement if applicable

    Enhanced convenience function to process a study query.
    
    Args:
        user_input: User's input in text, PDF, or image format
        context: Optional context dict
        
    Returns:
        Processed response from the orchestrator
    """
    orchestrator = StudyBuddyOrchestrator()
    return orchestrator.process_query(user_input, context)
