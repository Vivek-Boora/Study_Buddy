import streamlit as st
import os

# Where to save uploaded PDFs
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")

# Ensure folders exist
NOTES_DIR = os.path.join(DATA_DIR, "notes")
SYLLABUS_DIR = os.path.join(DATA_DIR, "syllabus")
QUESTIONS_DIR = os.path.join(DATA_DIR, "questions")

os.makedirs(NOTES_DIR, exist_ok=True)
os.makedirs(SYLLABUS_DIR, exist_ok=True)
os.makedirs(QUESTIONS_DIR, exist_ok=True)

st.set_page_config(page_title="Upload PDFs", page_icon="📂")

st.title("📂 Upload Study Material")

st.write("Upload your **syllabus**, **notes**, or **question bank PDFs**. They’ll be stored in the right folder for retrieval later.")

# Select category
category = st.selectbox(
    "Select file type:",
    ["Syllabus", "Notes", "Question Bank"]
)

uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

if uploaded_file is not None:
    # Decide save location
    if category == "Syllabus":
        save_path = os.path.join(SYLLABUS_DIR, uploaded_file.name)
    elif category == "Notes":
        save_path = os.path.join(NOTES_DIR, uploaded_file.name)
    else:
        save_path = os.path.join(QUESTIONS_DIR, uploaded_file.name)

    # Save PDF
    with open(save_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    st.success(f"✅ File saved to `{save_path}`")

    st.info("This file will be ingested by the backend when indexing runs.")
