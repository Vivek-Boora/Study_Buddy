
import streamlit as st
import sys
import os
import requests
import uuid
from requests.exceptions import RequestException

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from app.utils import handle_query, render_answer

# ---------------- CONFIG ---------------- #
st.set_page_config(page_title="Study Buddy", page_icon="📚", layout="wide")
st.title("📚 Study Buddy – Your AI Learning Assistant")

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

# --- Input + Drag-and-drop Upload --- #
st.markdown("""
<style>
.drag-drop-box {border: 2px dashed #888; border-radius: 8px; padding: 1.5em; text-align: center; background: #18191A; margin-bottom: 1em;}
.user-info {background: #2E3440; padding: 10px; border-radius: 8px; margin-bottom: 1em;}
</style>
""", unsafe_allow_html=True)

# Display user information
with st.container():
    st.markdown(f"""
    <div class="user-info">
        <h4>👤 User Information</h4>
        <p><strong>Username:</strong> {username}</p>
        <p><strong>Unique ID:</strong> <code>{user_id}</code></p>
        <p><em>This ID ensures your documents are completely isolated from other users.</em></p>
    </div>
    """, unsafe_allow_html=True)

with st.form("main_input_form"):
    query = st.text_input("🔍 Ask a question from your syllabus or notes:")
    uploaded_file = st.file_uploader("Drag & drop or browse a PDF/DOCX to add to your knowledge base:", type=["pdf", "docx"], key="main_upload")
    mode = st.radio("Choose Mode:", ["Easy", "Exam"])
    submit = st.form_submit_button("Submit")

# --- Handle file upload and embedding --- #
API_BASE = os.getenv("CHROMA_API_URL", "http://localhost:8000")

if uploaded_file:
    import tempfile
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_file.name)[1]) as tmp_file:
        tmp_file.write(uploaded_file.read())
        tmp_path = tmp_file.name

    # Upload to FastAPI backend using unique user ID
    try:
        with open(tmp_path, "rb") as f:
            files = {"file": (uploaded_file.name, f, uploaded_file.type)}
            resp = requests.post(f"{API_BASE}/users/{user_id}/upload", files=files, timeout=30)
        
        if resp.status_code == 200:
            data = resp.json()
            st.success(f"""
            ✅ Document uploaded successfully!
            
            **File:** {uploaded_file.name}
            **User:** {username} (ID: {user_id[:8]}...)
            **Chunks Created:** {data.get('chunks_added', 'Unknown')}
            **Collection:** {data.get('collection_name', 'Unknown')}
            """)
        else:
            st.error(f"❌ Upload failed with status {resp.status_code}: {resp.text}")
            
    except Exception as e:
        st.error(f"❌ Upload failed: {str(e)}")
        st.info("💡 Make sure the backend server is running on port 8000")
    finally:
        # Clean up temporary file
        try:
            os.unlink(tmp_path)
        except:
            pass

# --- Handle question answering --- #
if submit and query.strip():
    with st.spinner("🔍 Searching your personal knowledge base..."):
        try:
            # Query using unique user ID
            resp = requests.post(
                f"{API_BASE}/users/{user_id}/query", 
                json={"query": query, "top_k": 5}, 
                timeout=30
            )
            
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                
                if results:
                    st.subheader(f"📚 Search Results from {username}'s Collection")
                    st.info(f"Found {len(results)} relevant chunks from your documents")
                    
                    for i, result in enumerate(results, 1):
                        with st.expander(f"Result {i}: {result.get('source_file', 'Unknown')} (Score: {result.get('similarity_score', 0):.3f})"):
                            st.markdown(f"**Source:** {result.get('source_file', 'Unknown')}")
                            st.markdown(f"**Chunk:** {result.get('chunk_index', 'Unknown')}")
                            st.markdown(f"**Content:**")
                            st.write(result.get('content', 'No content'))
                    
                    # Generate AI answer based on found results
                    try:
                        result = handle_query(query, mode=mode.lower(), username=user_id)
                        render_answer(result, st)
                    except Exception as e:
                        st.warning(f"AI answer generation failed: {str(e)}")
                else:
                    st.info("📝 No relevant documents found in your collection. Try uploading some documents first!")
                    
            else:
                st.error(f"❌ Query failed with status {resp.status_code}: {resp.text}")
                
        except Exception as e:
            st.error(f"❌ Query failed: {str(e)}")
            st.info("💡 Make sure the backend server is running on port 8000")

# ---------------- USER DOCUMENTS SECTION ---------------- #
st.divider()
st.subheader("📁 Your Document Collection")

# Display user's documents
try:
    docs_resp = requests.get(f"{API_BASE}/users/{user_id}/documents", timeout=10)
    if docs_resp.status_code == 200:
        docs_data = docs_resp.json()
        documents = docs_data.get("documents", [])
        
        if documents:
            st.success(f"📚 You have {len(documents)} documents in your collection")
            
            for doc in documents:
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.write(f"📄 **{doc.get('filename', 'Unknown')}**")
                with col2:
                    st.write(f"Type: {doc.get('file_type', 'Unknown')}")
                    st.write(f"Size: {doc.get('size_bytes', 0)} bytes")
                with col3:
                    if st.button(f"🗑️ Delete", key=f"del_{doc.get('filename', '')}"):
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
            st.info("📝 No documents uploaded yet. Upload your first document above!")
    else:
        st.warning("⚠️ Could not retrieve document list")
        
except Exception as e:
    st.warning(f"⚠️ Could not connect to backend: {str(e)}")

# ---------------- COLLECTION STATISTICS ---------------- #
st.divider()
st.subheader("📊 Collection Statistics")

try:
    stats_resp = requests.get(f"{API_BASE}/users/{user_id}/stats", timeout=10)
    if stats_resp.status_code == 200:
        stats_data = stats_resp.json()
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Documents", stats_data.get("total_documents", 0))
        with col2:
            st.metric("Total Chunks", stats_data.get("total_chunks", 0))
        with col3:
            st.metric("Collection Name", stats_data.get("collection_name", "Unknown")[:20])
            
    else:
        st.warning("⚠️ Could not retrieve collection statistics")
        
except Exception as e:
    st.warning(f"⚠️ Could not connect to backend: {str(e)}")

# ---------------- QUIZ SECTION ---------------- #
st.divider()
st.subheader("📝 Practice Quiz Generator")

quiz_topic = st.text_input("Enter topic for quiz (e.g., Neural Networks):")

if st.button("Generate Quiz"):
    if quiz_topic.strip():
        with st.spinner("Creating quiz..."):
            try:
                result = handle_query(f"quiz on {quiz_topic}", mode=mode.lower(), username=user_id)
                st.subheader(f"Quiz on {quiz_topic}")
                for i, q in enumerate(result.get("answer", []), 1):
                    st.write(f"Q{i}. {q}")
            except Exception as e:
                st.error(f"Quiz generation failed: {str(e)}")

# ---------------- FOOTER ---------------- #
st.divider()
st.markdown(f"""
<div style="text-align: center; color: #888; font-size: 0.8em;">
    <p>Study Buddy - Multi-User RAG System</p>
    <p>User ID: {user_id[:8]}... | Session: {st.session_state.get('session_id', 'Unknown')}</p>
</div>
""", unsafe_allow_html=True)
