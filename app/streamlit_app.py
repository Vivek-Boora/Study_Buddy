import streamlit as st
import sys
import os

# Add project root to sys.path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.utils import handle_query, render_answer

# ---------------- CONFIG ---------------- #
st.set_page_config(page_title="Study Buddy", page_icon="📚", layout="wide")
st.title("📚 Study Buddy – Your AI Learning Assistant")

# ---------------- INPUT ---------------- #
query = st.text_input("🔍 Ask a question from your syllabus or notes:")
mode = st.radio("Choose Mode:", ["Easy", "Exam"])

if st.button("Get Answer"):
    if query.strip():
        with st.spinner("Thinking..."):
            result = handle_query(query, mode=mode.lower())
            render_answer(result, st)

# ---------------- QUIZ SECTION ---------------- #
st.divider()
st.subheader("📝 Practice Quiz Generator")

quiz_topic = st.text_input("Enter topic for quiz (e.g., Neural Networks):")

if st.button("Generate Quiz"):
    if quiz_topic.strip():
        with st.spinner("Creating quiz..."):
            result = handle_query(f"quiz on {quiz_topic}", mode=mode.lower())
            st.subheader(f"Quiz on {quiz_topic}")
            for i, q in enumerate(result.get("answer", []), 1):
                st.write(f"Q{i}. {q}")
