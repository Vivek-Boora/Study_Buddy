# backend/data_loader.py

# PDF and DOCX ingestion + chunking logic

import os
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from unstructured.partition.pdf import partition_pdf

def load_and_chunk(file_path, chunk_size=1000, chunk_overlap=200):
    """Load a PDF or DOCX file and split it into text chunks. Uses OCR fallback for scanned PDFs."""
    ext = os.path.splitext(file_path)[1].lower()
    documents = []
    if ext == ".pdf":
        try:
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            if not documents or all(len(doc.page_content.strip()) == 0 for doc in documents):
                raise ValueError("PDF text extraction failed, trying OCR fallback.")
        except Exception as e:
            print(f"[DEBUG] PyPDFLoader failed: {e}. Trying OCR fallback with unstructured...")
            elements = partition_pdf(file_path, ocr_languages="eng")
            text = "\n".join([el.text for el in elements if hasattr(el, 'text') and el.text])
            documents = [type('Doc', (), {'page_content': text, 'metadata': {'source': file_path}})()]
    elif ext in [".docx", ".doc"]:
        loader = Docx2txtLoader(file_path)
        documents = loader.load()
    else:
        raise ValueError("Unsupported file type: " + ext)
    print(f"[DEBUG] Loaded {len(documents)} document(s). First 500 chars: {documents[0].page_content[:500] if documents else 'None'}")
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    docs = text_splitter.split_documents(documents)
    print(f"[DEBUG] Split into {len(docs)} chunk(s). First chunk: {docs[0].page_content[:300] if docs else 'None'}")
    return docs

# PDF ingestion + Chroma indexing

# Only data loading and preprocessing logic should be here.
from backend.llm_chain import simple_ai_agent
