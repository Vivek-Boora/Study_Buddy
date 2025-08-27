import sys
import os

# Add the project root directory to the Python path
# This fixes the "ModuleNotFoundError: No module named 'backend'"
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Now the rest of your imports will work
import streamlit as st
import uuid
from backend.orchestrator import process_study_query
from backend.chroma_manager import chroma_manager

# --- Page Config ---
st.set_page_config(page_title="Study Buddy", page_icon="🎓", layout="wide")
st.title("🎓 Study Buddy – Your AI Learning Assistant")

# --- User Management ---
if 'user_id' not in st.session_state:
    st.session_state['user_id'] = str(uuid.uuid4())

# --- UI Components ---
with st.sidebar:
    st.header("Controls")
    st.write(f"**Session ID:** `{st.session_state.user_id}`")
    
    learning_mode = st.radio(
        "**Choose Learning Mode**",
        ("Easy", "Exam"),
        help="**Easy Mode:** Detailed, simple explanations. **Exam Mode:** Concise, bullet-point summaries."
    )
    
    st.header("Upload Documents")
    uploaded_file = st.file_uploader(
        "Upload a PDF or DOCX to your personal knowledge base:",
        type=["pdf", "docx"]
    )

    if uploaded_file and chroma_manager:
        with st.spinner(f"Processing '{uploaded_file.name}'..."):
            result = chroma_manager.add_document(st.session_state.user_id, uploaded_file)
            if result["success"]:
                st.success(f"Added {result.get('chunks_added', 'N/A')} chunks from '{result.get('filename', 'file')}' to your knowledge base.")
            else:
                st.error(f"Failed to process file: {result.get('error', 'Unknown error')}")

# --- Chat Interface ---
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! Ask me a question about your documents or a general topic."}]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("What would you like to know?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("AI is thinking..."):
            context = {
                "username": st.session_state.user_id,
                "mode": learning_mode.lower(),
            }
            response_data = process_study_query(prompt, context)
            
            answer = response_data.get("answer", "Sorry, I couldn't find an answer.")
            citations = response_data.get("citations", [])
            trace = response_data.get("routing_trace", "N/A")

            # In the original code, this logic was in render_answer. Moving it here for simplicity.
            if isinstance(answer, dict):
                 # Handle the 3-level-learning dictionary from the academic agent
                formatted_answer = (
                    f"**Basic Level:**\n{answer.get('basic', 'N/A')}\n\n"
                    f"**Intermediate Level:**\n{answer.get('intermediate', 'N/A')}\n\n"
                    f"**Advanced Level:**\n{answer.get('advanced', 'N/A')}"
                )
                st.markdown(formatted_answer)
            else:
                # Handle plain text answers (from personalization agent, etc.)
                st.markdown(answer)

            if citations:
                st.info(f"**Sources:** {', '.join(citations)}")
            
            with st.expander("Show Processing Details"):
                st.write(f"**Agent Path:** `{trace}`")
                st.write(f"**Learning Mode:** `{learning_mode}`")
                
            # Use the raw answer (string or dict) for session state to avoid re-formatting
            st.session_state.messages.append({"role": "assistant", "content": answer})