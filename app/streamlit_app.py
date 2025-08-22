import streamlit as st
import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.utils import handle_query, render_answer

# ---------------- CONFIG ---------------- #
st.set_page_config(page_title="Study Buddy", page_icon="📚", layout="wide")
st.title("📚 Study Buddy – Your AI Learning Assistant")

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
