

from backend.vector_store import load_and_chunk, embed_and_store
from backend.data_loader import simple_ai_agent
from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from rapidfuzz import process, fuzz
import os

def handle_query(query, mode="easy", username=None):
	"""
	Handles a user query by searching the vector store and sending context to the AI agent.
	Returns a dict with answer, citations, and agent info.
	"""
	# Preprocess query: lowercase, strip, basic typo tolerance
	clean_query = query.lower().strip()

	# Use user-specific ChromaDB
	if not username:
		username = "default"
	persist_directory = f"chroma_db/{username}"
	embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
	vectordb = Chroma(persist_directory=persist_directory, embedding_function=embeddings)

	# Get all documents' content for fuzzy matching
	all_docs = vectordb.get()['documents']
	# Use rapidfuzz to find best matches for typo tolerance
	best_matches = process.extract(clean_query, all_docs, scorer=fuzz.QRatio, limit=3)
	# Get the actual best-matching chunks
	matched_chunks = [all_docs[idx] for _, score, idx in best_matches if score > 60]
	# If no good fuzzy match, fallback to vector search
	if not matched_chunks:
		results = vectordb.similarity_search(clean_query, k=3)
		context = "\n".join([doc.page_content for doc in results])
	else:
		context = "\n".join(matched_chunks)

	prompt = f"Context:\n{context}\n\nQuestion: {query}\nAnswer:"
	answer = simple_ai_agent(prompt)
	return {
		"answer": answer,
		"citations": [],
		"agent": "Groq LLM"
	}
