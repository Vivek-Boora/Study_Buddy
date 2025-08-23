import streamlit as st
import sys
import os
import requests
import uuid
from requests.exceptions import RequestException
import tempfile

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.utils import handle_query, render_answer

# ---------------- CONFIG ---------------- #
st.set_page_config(page_title="Study Buddy", page_icon="", layout="wide")
st.title("Study Buddy – Your AI Learning Assistant")

# ---------------- USER MANAGEMENT ---------------- #
def generate_user_id():
    """Generate a unique UUID for the user if not exists."""
    if 'user_id' not in st.session_state:
        st.session_state['user_id'] = str(uuid.uuid4())
        st.session_state['username'] = f"user_{st.session_state['user_id'][:8]}"
    return st.session_state['user_id']

def get_user_info():
    """Get or create user information."""
    user_id = generate_user_id()
    username = st.session_state.get('username', f"user_{user_id[:8]}")
    return user_id, username

# Initialize user
user_id, username = get_user_info()

# ---------------- INPUT + UPLOAD ---------------- #
st.markdown("""
<style>
.user-info {background: #2E3440; padding: 10px; border-radius: 8px; margin-bottom: 1em;}
</style>
""", unsafe_allow_html=True)

# Display user info
with st.container():
    st.markdown(f"""
    <div class="user-info">
        <h4>User Information</h4>
        <p><strong>Username:</strong> {username}</p>
        <p><em>Your documents are completely isolated from other users.</em></p>
    </div>
    """, unsafe_allow_html=True)

# ---------------- FORM INPUT ---------------- #
API_BASE = os.getenv("CHROMA_API_URL", "http://localhost:8000")

# ---------------- UNIFIED CHAT INTERFACE ---------------- #
st.divider()
st.subheader("Chat with AI - Upload Documents & Ask Questions")

# Chat mode selector
chat_mode = st.selectbox(
    "Choose chat mode:",
    ["General", "Study Help", "Quick Answer", "Detailed Explanation"],
    help="Select how you want the AI to respond to your messages"
)

# File upload (optional)
uploaded_file = st.file_uploader(
    "Upload a PDF/DOCX to add to your knowledge base (optional):",
    type=["pdf", "docx"]
)

# Show current documents in collection for debugging
if uploaded_file:
    st.info(f"File ready: {uploaded_file.name} ({uploaded_file.size} bytes)")

# Chat input
chat_query = st.text_input(
    "Ask me anything (general questions, study help, document questions, etc.):",
    placeholder="e.g., How can I improve my study habits? What is machine learning? Tell me a joke! Or ask about your uploaded documents!"
)

# Send button
if st.button("Send Message", type="primary", use_container_width=True):
    if chat_query.strip():
        with st.spinner("AI is thinking..."):
            try:
                # First, automatically upload any file that's in the uploader
                if uploaded_file:
                    with st.spinner("Uploading document first..."):
                        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
                            tmp_file.write(uploaded_file.read())
                            tmp_path = tmp_file.name

                        try:
                            with open(tmp_path, "rb") as f:
                                files = {"file": (uploaded_file.name, f, uploaded_file.type)}
                                resp = requests.post(f"{API_BASE}/users/{user_id}/upload", files=files, timeout=30)
                            
                            if resp.status_code == 200:
                                data = resp.json()
                                st.success(f"Document '{uploaded_file.name}' uploaded successfully! ({data.get('chunks_added', 'Unknown')} chunks created)")
                                # Wait for document processing
                                import time
                                time.sleep(3)
                            else:
                                st.error(f"Upload failed with status {resp.status_code}: {resp.text}")
                                
                        except Exception as e:
                            st.error(f"Upload failed: {str(e)}")
                            st.info("Make sure the backend server is running on port 8000")
                        finally:
                            try:
                                os.unlink(tmp_path)
                            except:
                                pass
                
                # Map chat mode to query mode
                mode_mapping = {
                    "General": "simple",
                    "Study Help": "easy", 
                    "Quick Answer": "simple",
                    "Detailed Explanation": "exam"
                }
                query_mode = mode_mapping.get(chat_mode, "simple")
                
                # Use the same handle_query function for all queries
                chat_result = handle_query(chat_query, mode=query_mode, username=user_id)
                render_answer(chat_result, st)
                st.success("AI response generated!")
                
            except Exception as e:
                st.error(f"Chat failed: {str(e)}")
                st.info("Try asking a simpler question or check if the backend services are running")
    else:
        st.warning("Please enter a message to chat with AI!")

# Quick action buttons
st.markdown("**Quick Actions:**")
col1, col2, col3, col4 = st.columns(4)

with col1:
    if st.button("Say Hello", key="hello_btn"):
        chat_result = handle_query("hi", mode="simple", username=user_id)
        render_answer(chat_result, st)

with col2:
    if st.button("Study Tips", key="tips_btn"):
        chat_result = handle_query("study tips", mode="easy", username=user_id)
        render_answer(chat_result, st)

with col3:
    if st.button("Tell Joke", key="joke_btn"):
        chat_result = handle_query("tell me a joke", mode="simple", username=user_id)
        render_answer(chat_result, st)

with col4:
    if st.button("Motivation", key="motivation_btn"):
        chat_result = handle_query("motivation", mode="simple", username=user_id)
        render_answer(chat_result, st)

# Test AI functionality
if st.button("Test AI Connection", key="test_btn"):
    with st.spinner("Testing AI connection..."):
        try:
            test_result = handle_query("Say hello in one sentence.", mode="easy", username=user_id)
            if test_result and test_result.get("answer"):
                st.success("AI is working!")
                st.info(f"Test response: {test_result.get('answer')[:100]}...")
            else:
                st.error("AI is not responding properly")
                st.info(f"Response: {test_result}")
        except Exception as e:
            st.error(f"AI test failed: {str(e)}")

# ---------------- USER DOCUMENTS ---------------- #
st.divider()
st.subheader("Your Document Collection")
try:
    docs_resp = requests.get(f"{API_BASE}/users/{user_id}/documents", timeout=10)
    if docs_resp.status_code == 200:
        documents = docs_resp.json().get("documents", [])
        if documents:
            st.success(f"You have {len(documents)} documents in your collection")
            for doc in documents:
                col1, col2, col3 = st.columns([3,2,1])
                with col1:
                    st.write(f"**{doc.get('filename', 'Unknown')}**")
                with col2:
                    st.write(f"Type: {doc.get('file_type', 'Unknown')}")
                    st.write(f"Size: {doc.get('size_bytes', 0)} bytes")
                with col3:
                    if st.button(f"Delete", key=f"del_{doc.get('filename', '')}"):
                        try:
                            delete_resp = requests.delete(f"{API_BASE}/users/{user_id}/documents/{doc.get('filename', '')}")
                            if delete_resp.status_code == 200:
                                st.success("Document deleted!")
                                st.rerun()
                            else:
                                st.error("Failed to delete document")
                        except Exception as e:
                            st.error(f"Delete failed: {str(e)}")
        else:
            st.info("No documents uploaded yet.")
    else:
        st.warning("Could not retrieve document list")
except Exception as e:
    st.warning(f"Could not connect to backend: {str(e)}")

# ---------------- RAG PIPELINE INFO ---------------- #
st.divider()
st.subheader("How It Works")
st.markdown("""
Our RAG pipeline ensures every answer is grounded in your study materials:

1. **Document Upload**: PDF/DOCX converted to text chunks
2. **Vector Embeddings**: Chunks converted to semantic vectors using all-MiniLM-L6-v2
3. **Storage**: Vectors stored in ChromaDB with user isolation
4. **Query Processing**: Your question converted to vector and searched
5. **Context Retrieval**: Most relevant chunks found through similarity
6. **AI Analysis**: LLM generates answer using retrieved context
7. **Delivery**: Intelligent answer with source citations
""", unsafe_allow_html=True)

# ---------------- DESCRIPTION ---------------- #
st.markdown("""
This AI-powered study assistant uses a sophisticated RAG (Retrieval-Augmented Generation) pipeline to provide 
accurate, well-sourced answers to your academic questions. Every query goes through multiple specialized agents 
to ensure quality and relevance.
""")

# ---------------- INPUT ---------------- #
st.subheader("🔍 Ask Your Question")
query = st.text_input("Enter your question from your study materials:", placeholder="e.g., What are the key principles of machine learning?")

col1, col2 = st.columns([1, 1])
with col1:
    mode = st.radio("Choose Learning Mode:", ["Easy", "Exam"], help="Easy: Detailed explanations, Exam: Concise key points")

with col2:
    if st.button("🚀 Get Answer", type="primary", use_container_width=True):
        if query.strip():
            with st.spinner("🤔 Processing your question through the RAG pipeline..."):
                result = handle_query(query, mode=mode.lower())
                render_answer(result, st)
        else:
            st.warning("Please enter a question to get started.")

# ---------------- RAG PIPELINE INFO ---------------- #
st.divider()
st.subheader("🔬 How It Works")

st.markdown("""
Our RAG pipeline ensures every answer is grounded in your study materials:

1. **🔒 Safety Check**: Guardrail agent validates your query
2. **🔍 Retrieval**: Relevant information chunks are fetched from your materials  
3. **🔄 Reranking**: Chunks are intelligently reordered for optimal relevance
4. **📚 Analysis**: Academic agent generates a comprehensive answer
5. **✨ Personalization**: Response is tailored to your learning mode
6. **🎯 Delivery**: Final answer with citations and reranked data
""")

# ---------------- AGENT STATUS ---------------- #
st.subheader("🤖 Agent Status")
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.success("🔒 Guardrail Agent")
    st.caption("Ready")

with col2:
    st.success("🔍 Retriever")
    st.caption("Ready")

with col3:
    st.success("🔄 Reranker Agent")
    st.caption("Ready")

with col4:
    st.success("📚 Academic Agent")
    st.caption("Ready")

# ---------------- FOOTER ---------------- #
st.divider()
st.caption("Built with Streamlit • Powered by AI Agents • RAG Pipeline Architecture")
st.markdown(f"""
<div style="text-align: center; color: #888; font-size: 0.8em;">
    <p>Study Buddy - Multi-User RAG System</p>
    <p>Session: {st.session_state.get('session_id', 'Unknown')}</p>
</div>
""", unsafe_allow_html=True)

