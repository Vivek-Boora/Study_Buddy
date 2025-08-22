# Utility to analyze the first PDF in data/syllabus/ and summarize it with the AI agent
import glob
from backend.data_loader import simple_ai_agent

def analyze_first_syllabus_pdf():
	pdf_files = glob.glob(os.path.join("data", "syllabus", "*.pdf"))
	if not pdf_files:
		return "No PDF found in data/syllabus/"
	docs = load_and_chunk(pdf_files[0])
	vectordb = embed_and_store(docs)
	# Get a summary of the document
	context = "\n".join([doc.page_content for doc in docs[:3]])
	prompt = f"Analyze and summarize the following syllabus content:\n{context}\n\nSummary:"
	return simple_ai_agent(prompt)
# ChromaDB/FAISS retrieval utils

import os
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

def load_and_chunk(file_path, chunk_size=1000, chunk_overlap=200):
	"""Load a PDF or DOCX file and split it into text chunks."""
	ext = os.path.splitext(file_path)[1].lower()
	if ext == ".pdf":
		loader = PyPDFLoader(file_path)
	elif ext in [".docx", ".doc"]:
		loader = Docx2txtLoader(file_path)
	else:
		raise ValueError("Unsupported file type: " + ext)
	documents = loader.load()
	text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
	docs = text_splitter.split_documents(documents)
	return docs

def embed_and_store(docs, username):
	"""Embed the chunks and store them in a user-specific ChromaDB."""
	persist_directory = f"chroma_db/{username}"
	embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
	vectordb = Chroma.from_documents(docs, embedding=embeddings, persist_directory=persist_directory)
	vectordb.persist()
	return vectordb

# Example usage:
# docs = load_and_chunk("../data/notes/sample.pdf")
# vectordb = embed_and_store(docs)
