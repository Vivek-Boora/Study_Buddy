import sys
import os
import requests
import uuid
from requests.exceptions import RequestException

# Add project root to sys.path (so backend can be imported)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

try:
    from backend.llm_chain import simple_ai_agent
except ImportError:
    # Fallback: try direct import
    sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))
    from llm_chain import simple_ai_agent

def handle_query(query, mode="easy", username=None):
    """
    Handles ALL user queries through the AI agent system.
    Uses the orchestrator to process queries with AI agents for refined answers.
    Now includes automatic RAG detection for document-based queries.
    """
    
    # Simple queries that get predefined responses
    simple_queries = {
        "hi": "Hello! I'm your Study Buddy AI assistant. I'm here to help you with your studies! You can ask me questions, upload documents for analysis, or just chat. What would you like to know?",
        "hello": "Hello! I'm your Study Buddy AI assistant. I'm here to help you with your studies! You can ask me questions, upload documents for analysis, or just chat. What would you like to know?",
        "hey": "Hey there! I'm your Study Buddy AI assistant. I'm here to help you with your studies! You can ask me questions, upload documents for analysis, or just chat. What would you like to know?",
        "how are you": "I'm doing great, thank you for asking! I'm ready to help you with your studies. What would you like to work on today?",
        "what can you do": "I'm your Study Buddy AI assistant! Here's what I can do:\n\n**Document Analysis**: Upload PDFs/DOCs and I'll help you understand them\n**Smart Q&A**: Ask questions about your study materials\n**Study Help**: Get explanations, summaries, and study tips\n**Personalized Learning**: Choose your difficulty level (Easy/Medium/Exam)\n\nJust upload some documents or ask me a question!",
        "help": "I'm your Study Buddy AI assistant! Here's what I can do:\n\n**Document Analysis**: Upload PDFs/DOCs and I'll help you understand them\n**Smart Q&A**: Ask questions about your study materials\n**Study Help**: Get explanations, summaries, and study tips\n**Personalized Learning**: Choose your difficulty level (Easy/Medium/Exam)\n\nJust upload some documents or ask me a question!",
        "who are you": "I'm Study Buddy, your AI-powered study assistant! I'm designed to help you learn more effectively by:\n\n• Analyzing your study materials\n• Answering questions with context\n• Providing personalized explanations\n• Helping you prepare for exams\n\nI'm here to make your learning journey easier and more engaging!",
        "what are you": "I'm Study Buddy, your AI-powered study assistant! I'm designed to help you learn more effectively by:\n\n• Analyzing your study materials\n• Answering questions with context\n• Providing personalized explanations\n• Helping you prepare for exams\n\nI'm here to make your learning journey easier and more engaging!",
        "what is your name": "My name is Study Buddy! I'm your AI-powered study assistant designed to help you learn more effectively.",
        "introduction": "I'm Study Buddy, your AI-powered study assistant! I'm designed to help you learn more effectively by:\n\n• Analyzing your study materials\n• Answering questions with context\n• Providing personalized explanations\n• Helping you prepare for exams\n\nI'm here to make your learning journey easier and more engaging!",
        "thanks": "You're very welcome! I'm happy to help. Is there anything else you'd like to know or work on?",
        "thank you": "You're very welcome! I'm happy to help. Is there anything else you'd like to know or work on?",
        "bye": "Goodbye! Good luck with your studies! Feel free to come back anytime you need help.",
        "goodbye": "Goodbye! Good luck with your studies! Feel free to come back anytime you need help.",
        "joke": "Here's a study-related joke for you!\n\nWhy did the math book look so sad?\nBecause it had too many problems!\n\nBut don't worry, I'm here to help you solve those problems!",
        "tell me a joke": "Here's a study-related joke for you!\n\nWhy did the math book look so sad?\nBecause it had too many problems!\n\nBut don't worry, I'm here to help you solve those problems!",
        "study tips": "Here are some great study tips!\n\n**Set Clear Goals**: Break down your study sessions into specific objectives\n**Use the Pomodoro Technique**: 25 minutes of focused study, then 5-minute breaks\n**Active Recall**: Test yourself instead of just re-reading\n**Spaced Repetition**: Review material at increasing intervals\n**Teach Others**: Explain concepts to friends or even to yourself\n**Get Good Sleep**: Your brain consolidates learning while you sleep\n\nWant me to elaborate on any of these tips?",
        "how to study": "Here are some great study tips!\n\n**Set Clear Goals**: Break down your study sessions into specific objectives\n**Use the Pomodoro Technique**: 25 minutes of focused study, then 5-minute breaks\n**Active Recall**: Test yourself instead of just re-reading\n**Spaced Repetition**: Review material at increasing intervals\n**Teach Others**: Explain concepts to friends or even to yourself\n**Get Good Sleep**: Your brain consolidates learning while you sleep\n\nWant me to elaborate on any of these tips?",
        "motivation": "You've got this! Here's some study motivation:\n\n**Every expert was once a beginner** - You're on the right path!\n**Knowledge is power** - Every concept you learn makes you stronger\n**Small progress is still progress** - Celebrate every step forward\n**Your future self will thank you** - Today's effort builds tomorrow's success\n**Challenges make you grow** - Embrace the learning process\n\nRemember: You're not just studying, you're building your future! What would you like to work on today?",
        "i'm tired": "I understand! Studying can be exhausting. Here are some gentle suggestions:\n\n**Take a short break** - Even 5-10 minutes can refresh your mind\n**Stay hydrated** - Dehydration can make you feel more tired\n**Get some fresh air** - A quick walk can boost your energy\n**Listen to upbeat music** - Sometimes a change of pace helps\n**Have a healthy snack** - Your brain needs fuel to function\n\nRemember: It's okay to rest! Your brain needs breaks to process what you've learned. Maybe try a shorter study session or come back when you're feeling more refreshed?",
        "good morning": "Good morning! What a great time to start learning! What would you like to work on today?",
        "good afternoon": "Good afternoon! How's your study session going? Need any help?",
        "good evening": "Good evening! Perfect time for some focused study. What's on your mind?"
    }
    
    # Check if this is a simple query
    query_lower = query.lower().strip()
    
    # Check for exact matches first
    if query_lower in simple_queries:
        return {
            "answer": simple_queries[query_lower],
            "citations": [],
            "agent": "Study Buddy AI",
            "query_type": "simple"
        }
    
    # Check for partial matches (like "hi there" should match "hi")
    for simple_query, response in simple_queries.items():
        if simple_query in query_lower:
            return {
                "answer": response,
                "citations": [],
                "agent": "Study Buddy AI",
                "query_type": "simple"
            }
    
    # For all other queries, use the AI agent system with RAG
    try:
        # Try to use the AI agent orchestrator first
        try:
            from backend.orchestrator import process_study_query
            
            # Build enhanced context for the AI agent with RAG support
            context = {
                "mode": mode.lower() if mode else "simple",
                "username": username,  # This is crucial for RAG functionality
                "user_id": username,   # Alternative key for compatibility
                "query": query
            }
            
            print(f"Using AI Agent System for query: {query[:100]}...")
            print(f"Context: {context}")
            print(f"Username for RAG: {username}")
            
            # Process through AI agent system
            ai_result = process_study_query(query, context)
            
            if ai_result and ai_result.get("answer"):
                print(f"AI Agent System returned: {ai_result.get('agent', 'Unknown')}")
                print(f"RAG used: {ai_result.get('rag_used', False)}")
                
                return {
                    "answer": ai_result["answer"],
                    "citations": ai_result.get("citations", []),
                    "agent": ai_result.get("agent", "AI Agent System"),
                    "query_type": "ai_agent",
                    "routing_trace": ai_result.get("routing_trace", ""),
                    "personalized": ai_result.get("personalized", False),
                    "mode": ai_result.get("context_used", {}).get("mode", mode),
                    "rag_used": ai_result.get("rag_used", False),
                    "rag_sources": ai_result.get("rag_sources", []),
                    "chunks_retrieved": ai_result.get("rag_chunks_retrieved", 0)
                }
            else:
                print("AI Agent System returned empty result, falling back to LLM")
                raise Exception("AI Agent System returned empty result")
                
        except ImportError as e:
            print(f"Could not import AI agent system: {e}")
            raise Exception("AI Agent System not available")
        except Exception as ai_error:
            print(f"AI Agent System failed: {ai_error}")
            raise ai_error
    
    except Exception as e:
        print(f"AI Agent System failed, falling back to simple LLM: {e}")
        
        # Fallback to simple LLM if AI agent system fails
        try:
            # Add context about the learning mode if specified
            if mode and mode.lower() in ["easy", "exam"]:
                enhanced_query = f"Question: {query}\n\nPlease provide an answer suitable for {mode.lower()} level learning. Keep it clear and helpful."
            else:
                enhanced_query = f"Question: {query}\n\nPlease provide a clear and helpful answer."
            
            # Debug: Check if we can get a response
            print(f"DEBUG: Calling simple_ai_agent with query: {enhanced_query[:100]}...")
            
            # Simple timeout protection - just call the function directly
            # If it hangs, the user will see the spinner and can refresh
            response = simple_ai_agent(enhanced_query)
            
            print(f"DEBUG: Got response: {response[:100] if response else 'None'}...")
            
            if not response or response.startswith("Error:"):
                # LLM failed, provide a helpful fallback
                return {
                    "answer": f"I'm having trouble connecting to the AI service right now. Here's what I can tell you about your query:\n\n**Query:** {query}\n\n**Issue:** The AI service is not responding. This could be due to:\n\n1. Missing API key (GROQ_API_KEY)\n2. Network connectivity issues\n3. Service temporarily unavailable\n\n**What you can do:**\n• Check if you have set the GROQ_API_KEY environment variable\n• Try asking a simple question like 'hi' or 'help'\n• Upload documents for document-based analysis\n\n**Error details:** {response}",
                    "citations": [],
                    "agent": "Study Buddy AI (Fallback)",
                    "query_type": "llm_error"
                }
            
            # Clean up the response if it's too long
            if len(response) > 2000:
                response = response[:2000] + "...\n\n*[Response was truncated for readability]*"
            
            return {
                "answer": response,
                "citations": [],
                "agent": "Study Buddy AI (LLM Fallback)",
                "query_type": "llm_fallback"
            }
            
        except Exception as llm_error:
            print(f"LLM fallback also failed: {llm_error}")
            return {
                "answer": f"I'm sorry, but I'm having trouble processing your query right now.\n\n**Query:** {query}\n\n**Issue:** Both the AI agent system and the language model are not responding.\n\n**What you can do:**\n• Try asking a simple question like 'hi' or 'help'\n• Check if the backend services are running\n• Upload documents for document-based analysis\n• Try again in a few moments\n\n**Technical details:** {str(e)}",
                "citations": [],
                "agent": "Study Buddy AI (System Error)",
                "query_type": "system_error"
            }

def render_answer(answer_data, st):
    """Render the answer with proper formatting and AI agent metadata including RAG information."""
    if not answer_data:
        return "No response received."
    
    answer = answer_data.get("answer", "No answer provided")
    agent = answer_data.get("agent", "Unknown")
    query_type = answer_data.get("query_type", "unknown")
    
    # Format the response
    st.markdown(f"**{agent}**")
    st.markdown("---")
    
    if isinstance(answer, dict):
        # Handle structured responses
        if 'basic_level' in answer and 'medium_level' in answer and 'advanced_level' in answer:
            # 3-level response
            st.markdown("### **Multi-Level Explanation**")
            
            # Basic Level
            if answer['basic_level']:
                st.markdown("#### **Basic Level**")
                if isinstance(answer['basic_level'], dict):
                    st.markdown(f"**{answer['basic_level'].get('title', 'Basic Concepts')}**")
                    st.markdown(answer['basic_level'].get('description', ''))
                    if answer['basic_level'].get('points'):
                        for point in answer['basic_level']['points']:
                            st.markdown(f"• {point}")
                else:
                    st.markdown(str(answer['basic_level']))
            
            # Medium Level
            if answer['medium_level']:
                st.markdown("#### **Medium Level**")
                if isinstance(answer['medium_level'], dict):
                    st.markdown(f"**{answer['medium_level'].get('title', 'Intermediate Concepts')}**")
                    st.markdown(answer['medium_level'].get('description', ''))
                    if answer['medium_level'].get('points'):
                        for point in answer['medium_level']['points']:
                            st.markdown(f"• {point}")
                else:
                    st.markdown(str(answer['medium_level']))
            
            # Advanced Level
            if answer['advanced_level']:
                st.markdown("#### **Advanced Level**")
                if isinstance(answer['advanced_level'], dict):
                    st.markdown(f"**{answer['advanced_level'].get('title', 'Advanced Concepts')}**")
                    st.markdown(answer['advanced_level'].get('description', ''))
                    if answer['advanced_level'].get('points'):
                        for point in answer['advanced_level']['points']:
                            st.markdown(f"• {point}")
                else:
                    st.markdown(str(answer['advanced_level']))
        else:
            # Other structured responses
            for key, value in answer.items():
                st.markdown(f"**{key.title()}:** {value}")
    else:
        # Simple text response
        st.markdown(answer)
    
    # Show AI Agent metadata
    st.markdown("---")
    
    # Show RAG information if used
    rag_used = answer_data.get("rag_used", False)
    if rag_used:
        st.markdown("🔍 **RAG Enhanced Response**")
        
        # Show document sources
        rag_sources = answer_data.get("rag_sources", [])
        if rag_sources:
            st.markdown("**📚 Sources from your documents:**")
            for source in rag_sources:
                st.markdown(f"• {source}")
        
        # Show chunks retrieved
        chunks_retrieved = answer_data.get("chunks_retrieved", 0)
        if chunks_retrieved:
            st.markdown(f"**📊 Content chunks analyzed:** {chunks_retrieved}")
        
        st.markdown("---")
    
    # Show routing trace if available
    routing_trace = answer_data.get("routing_trace", "")
    if routing_trace:
        st.markdown(f"**🤖 AI Processing Path:** {routing_trace}")
    
    # Show personalization info if available
    personalized = answer_data.get("personalized", False)
    if personalized:
        mode = answer_data.get("mode", "unknown")
        st.markdown(f"**🎯 Personalization:** {mode.upper()} mode")
    
    # Show query type
    if query_type != "simple":
        st.markdown(f"**🔍 Query Type:** {query_type}")
    
    # Show citations if available
    citations = answer_data.get("citations", [])
    if citations:
        st.markdown("---")
        st.markdown("**📖 Citations:**")
        for citation in citations:
            st.markdown(f"• {citation}")
    
    # Show additional metadata for AI agent responses
    if query_type == "ai_agent":
        st.markdown("---")
        st.markdown("**🤖 AI Agent Details:**")
        
        # Show which agent was used
        if agent and agent != "Unknown":
            st.markdown(f"• **Agent:** {agent}")
        
        # Show if personalization was applied
        if personalized:
            st.markdown("• **Personalization:** Applied")
        else:
            st.markdown("• **Personalization:** Not applied")
        
        # Show mode used
        mode = answer_data.get("mode", "unknown")
        if mode:
            st.markdown(f"• **Learning Mode:** {mode.upper()}")
        
        # Show RAG status
        if rag_used:
            st.markdown("• **RAG:** ✅ Document-based answer")
        else:
            st.markdown("• **RAG:** ❌ General knowledge answer")

from backend.orchestrator import process_study_query

def handle_query(query: str, mode: str = "easy") -> dict:
    """Handle a user query through the orchestrator."""
    context = {"mode": mode}
    return process_study_query(query, context)

def render_answer(result: dict, st):
    """Display the orchestrator's output with RAG visualization and reranked chunks."""
    
    # Display the final answer
    st.subheader("🎯 Final Answer")
    st.markdown(result.get("answer", "⚠️ No answer found."))
    
    # Display citations
    if result.get("citations"):
        st.subheader("📖 Citations")
        for citation in result["citations"]:
            st.write(f"- {citation}")
    
    # Display RAG pipeline visualization
    st.subheader("🔄 RAG Pipeline Flow")
    st.markdown("""
    ```
    User Query → Retriever → Reranker → Academic Agent → Personalization → Final Answer
    ```
    """)
    
    # Display reranked chunks
    if result.get("reranked_chunks"):
        st.subheader("📊 Reranked Data")
        st.info("🔄 **Reranked: Yes** - These chunks were reordered by the reranker agent for optimal relevance.")
        
        # Show top 3 reranked chunks in collapsible panels
        for i, chunk in enumerate(result["reranked_chunks"][:3], 1):
            with st.expander(f"Chunk {i} (Score: {chunk.get('score', 'N/A')})"):
                st.write("**Content:**")
                st.write(chunk.get("content", "No content available"))
                
                if chunk.get("metadata"):
                    metadata = chunk["metadata"]
                    st.write("**Metadata:**")
                    st.write(f"- **Filename:** {metadata.get('filename', 'Unknown')}")
                    st.write(f"- **Page:** {metadata.get('page', 'N/A')}")
                    st.write(f"- **Unit:** {metadata.get('unit', 'N/A')}")
                    st.write(f"- **Module:** {metadata.get('module', 'N/A')}")
    
    # Display orchestrator information
    st.caption(f"🤖 Orchestrated by: {result.get('orchestrator_name', 'StudyBuddyOrchestrator')}")
    
    # Display status if available
    if result.get("status"):
        status_color = "🟢" if result["status"] == "success" else "🟡"
        st.caption(f"{status_color} Status: {result['status']}")
