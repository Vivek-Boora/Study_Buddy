# backend/chroma_manager.py
import os
import uuid
import shutil
from typing import Dict, List
import logging
import fitz  # PyMuPDF

import chromadb
from sentence_transformers import SentenceTransformer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MultiUserChromaManager:
    def __init__(self, base_persist_dir: str = "chroma_db", base_uploads_dir: str = "data/uploads"):
        self.base_persist_dir = base_persist_dir
        self.base_uploads_dir = base_uploads_dir
        self._ensure_directories()

        try:
            self.embedding_model = SentenceTransformer("all-MiniLM-L6-v2", device="cpu")
            logger.info("Embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load embeddings model: {e}")
            raise

    def _ensure_directories(self):
        os.makedirs(self.base_persist_dir, exist_ok=True)
        os.makedirs(self.base_uploads_dir, exist_ok=True)

    def _get_user_upload_dir(self, user_id: str) -> str:
        user_dir = os.path.join(self.base_uploads_dir, user_id)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

    def _get_user_chroma_client(self, user_id: str):
        user_chroma_dir = os.path.join(self.base_persist_dir, user_id)
        return chromadb.PersistentClient(path=user_chroma_dir)

    def get_or_create_user_collection(self, user_id: str, collection_name: str = "documents"):
        user_client = self._get_user_chroma_client(user_id)
        return user_client.get_or_create_collection(name=collection_name)

    def _save_uploaded_file(self, user_id: str, uploaded_file) -> str:
        user_upload_dir = self._get_user_upload_dir(user_id)
        file_path = os.path.join(user_upload_dir, uploaded_file.name)
        with open(file_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        return file_path

    def _extract_and_chunk_text(self, file_path: str, chunk_size: int = 400, chunk_overlap: int = 50) -> List[str]:
        doc = fitz.open(file_path)
        full_text = ""
        for page in doc:
            full_text += page.get_text() + "\n"
        doc.close()

        if not full_text.strip():
            return []

        words = full_text.split()
        chunks = []
        for i in range(0, len(words), chunk_size - chunk_overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)
        
        logger.info(f"Extracted and split '{os.path.basename(file_path)}' into {len(chunks)} chunks.")
        return chunks

    def add_document(self, user_id: str, uploaded_file, collection_name: str = "documents"):
        try:
            saved_file_path = self._save_uploaded_file(user_id, uploaded_file)
            chunks = self._extract_and_chunk_text(saved_file_path)

            if not chunks:
                return {"success": False, "error": "No text content could be extracted."}

            collection = self.get_or_create_user_collection(user_id, collection_name)
            
            ids = [str(uuid.uuid4()) for _ in chunks]
            metadatas = [{"source_file": uploaded_file.name, "chunk_index": i} for i in range(len(chunks))]

            # Embed the documents before adding them
            embeddings = self.embedding_model.encode(chunks).tolist()

            collection.add(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)
            return {"success": True, "filename": uploaded_file.name, "chunks_added": len(chunks)}
        except Exception as e:
            logger.error(f"Error adding document for user {user_id}: {e}")
            return {"success": False, "error": str(e)}

    def query_user_collection(self, user_id: str, query_text: str, top_k: int = 15, collection_name: str = "documents"):
        try:
            collection = self.get_or_create_user_collection(user_id, collection_name)
            if collection.count() == 0:
                return {"results": []}

            # --- DEFINITIVE FIX IS HERE ---
            # 1. Manually create the embedding for the query text.
            query_embedding = self.embedding_model.encode(query_text).tolist()
            
            # 2. Use the embedding vector directly for the query.
            results = collection.query(query_embeddings=[query_embedding], n_results=top_k)
            # --- END OF FIX ---
            
            formatted_results = [
                {"content": doc, "metadata": meta}
                for doc, meta in zip(results.get("documents", [[]])[0], results.get("metadatas", [[]])[0])
            ]
            return {"success": True, "results": formatted_results}
        except Exception as e:
            logger.error(f"Error querying collection for user {user_id}: {e}")
            return {"success": False, "error": str(e)}

try:
    chroma_manager = MultiUserChromaManager()
except Exception as e:
    logger.warning(f"Could not initialize ChromaDB manager: {e}")
    chroma_manager = None