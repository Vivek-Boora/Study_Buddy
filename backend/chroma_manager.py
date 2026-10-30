"""
Per-student document store built on LangChain components:

    Loader (PyPDF / Docx2txt / Text)  ->  RecursiveCharacterTextSplitter
    ->  HuggingFaceEmbeddings (all-MiniLM-L6-v2)  ->  Chroma (one collection per student)

Every student gets an isolated Chroma collection, so documents never leak between users.
"""
import hashlib
import re
import shutil
import time
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import chromadb
from chromadb.config import Settings
from langchain_chroma import Chroma
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.config import (CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, EMBEDDING_MODEL,
                            TOP_K, UPLOAD_DIR)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def collection_name_for(user_id: str) -> str:
    """Chroma names allow [a-zA-Z0-9._-], 3-512 chars; hash keeps arbitrary ids safe and short."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", user_id.lower()).strip("-")[:40] or "user"
    digest = hashlib.sha1(user_id.encode("utf-8")).hexdigest()[:10]
    return f"student-{slug}-{digest}"


class ChromaManager:
    def __init__(self, persist_directory: Path = CHROMA_DIR):
        self.persist_directory = Path(persist_directory)
        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(anonymized_telemetry=False, allow_reset=False),
        )
        self._embeddings = None
        self._stores: Dict[str, Chroma] = {}
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    # ---------- LangChain building blocks ---------- #
    @property
    def embeddings(self):
        # Loaded lazily: the model takes a few seconds and isn't needed for listing documents.
        if self._embeddings is None:
            from langchain_huggingface import HuggingFaceEmbeddings
            self._embeddings = HuggingFaceEmbeddings(
                model_name=EMBEDDING_MODEL,
                encode_kwargs={"normalize_embeddings": True},
            )
        return self._embeddings

    def _store(self, user_id: str) -> Chroma:
        name = collection_name_for(user_id)
        if name not in self._stores:
            self._stores[name] = Chroma(
                client=self.client,
                collection_name=name,
                embedding_function=self.embeddings,
                collection_metadata={"hnsw:space": "cosine", "user_id": user_id},
            )
        return self._stores[name]

    def _raw_collection(self, user_id: str):
        try:
            return self.client.get_collection(collection_name_for(user_id))
        except Exception:
            return None

    @staticmethod
    def _load(file_path: Path) -> List[Document]:
        ext = file_path.suffix.lower()
        if ext == ".pdf":
            loader = PyPDFLoader(str(file_path))
        elif ext == ".docx":
            loader = Docx2txtLoader(str(file_path))
        else:
            loader = TextLoader(str(file_path), autodetect_encoding=True)
        return loader.load()

    # ---------- Public API ---------- #
    def add_document(self, user_id: str, file_path: str, original_filename: str) -> Dict[str, Any]:
        src = Path(file_path)
        ext = Path(original_filename).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            return {"success": False, "error": f"Unsupported file type '{ext}'. Use PDF, DOCX, TXT or MD."}

        # Re-uploading a file with the same name replaces the old copy instead of duplicating chunks.
        self.delete_user_document(user_id, original_filename)

        user_dir = UPLOAD_DIR / collection_name_for(user_id)
        user_dir.mkdir(parents=True, exist_ok=True)
        stored_path = user_dir / original_filename
        shutil.copyfile(src, stored_path)

        try:
            pages = self._load(stored_path)
        except Exception as e:
            return {"success": False, "error": f"Could not read the file: {e}"}

        pages = [p for p in pages if p.page_content and p.page_content.strip()]
        if not pages:
            return {"success": False, "error": "No extractable text found (scanned PDFs need OCR first)."}

        chunks = self.splitter.split_documents(pages)
        doc_id = hashlib.sha1(f"{user_id}:{original_filename}:{time.time()}".encode()).hexdigest()[:16]
        uploaded_at = datetime.now().isoformat(timespec="seconds")
        for i, chunk in enumerate(chunks):
            page = chunk.metadata.get("page")
            chunk.metadata = {
                "user_id": user_id,
                "document_id": doc_id,
                "source_file": original_filename,
                "page": int(page) + 1 if isinstance(page, int) else 0,
                "chunk_index": i,
                "uploaded_at": uploaded_at,
            }

        ids = [f"{doc_id}-{i}" for i in range(len(chunks))]
        store = self._store(user_id)
        batch = 256
        for start in range(0, len(chunks), batch):
            store.add_documents(chunks[start:start + batch], ids=ids[start:start + batch])

        return {
            "success": True,
            "document_id": doc_id,
            "filename": original_filename,
            "pages": len(pages),
            "chunks_added": len(chunks),
            "collection_name": collection_name_for(user_id),
        }

    def query_user_collection(self, user_id: str, query: str, top_k: int = TOP_K,
                              sources: Optional[List[str]] = None) -> Dict[str, Any]:
        if self._raw_collection(user_id) is None or self._raw_collection(user_id).count() == 0:
            return {"success": True, "results": [], "message": "No documents uploaded yet."}
        where = None
        if sources:
            where = {"source_file": sources[0]} if len(sources) == 1 else {"source_file": {"$in": sources}}
        hits = self._store(user_id).similarity_search_with_relevance_scores(query, k=top_k, filter=where)
        results = [
            {
                "content": doc.page_content,
                "source_file": doc.metadata.get("source_file", "unknown"),
                "page": doc.metadata.get("page", 0),
                "chunk_index": doc.metadata.get("chunk_index", 0),
                "similarity_score": round(float(score), 4),
                "metadata": doc.metadata,
            }
            for doc, score in hits
        ]
        return {"success": True, "results": results, "message": f"Found {len(results)} chunks."}

    def has_documents(self, user_id: str) -> bool:
        col = self._raw_collection(user_id)
        return bool(col and col.count())

    def get_user_documents(self, user_id: str) -> Dict[str, Any]:
        col = self._raw_collection(user_id)
        docs: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        if col is not None and col.count():
            metas = col.get(include=["metadatas"])["metadatas"]
            for m in metas:
                name = m.get("source_file", "unknown")
                d = docs.setdefault(name, {"filename": name, "chunks": 0, "pages": 0,
                                           "uploaded_at": m.get("uploaded_at", "")})
                d["chunks"] += 1
                d["pages"] = max(d["pages"], int(m.get("page", 0) or 0))
        documents = sorted(docs.values(), key=lambda d: d["uploaded_at"], reverse=True)
        return {"success": True, "documents": documents, "total_documents": len(documents),
                "total_chunks": sum(d["chunks"] for d in documents)}

    def delete_user_document(self, user_id: str, filename: str) -> Dict[str, Any]:
        col = self._raw_collection(user_id)
        if col is None:
            return {"success": False, "error": "Document not found."}
        existing = col.get(where={"source_file": filename}, include=[])["ids"]
        if not existing:
            return {"success": False, "error": "Document not found."}
        col.delete(ids=existing)
        stored = UPLOAD_DIR / collection_name_for(user_id) / filename
        stored.unlink(missing_ok=True)
        return {"success": True, "deleted_chunks": len(existing)}

    def get_collection_stats(self, user_id: str) -> Dict[str, Any]:
        info = self.get_user_documents(user_id)
        return {"success": True, "user_id": user_id, "collection_name": collection_name_for(user_id),
                "total_documents": info["total_documents"], "total_chunks": info["total_chunks"]}

    def get_system_info(self) -> Dict[str, Any]:
        cols = self.client.list_collections()
        students = [c for c in cols if c.name.startswith("student-")]
        return {"success": True, "total_collections": len(cols), "student_collections": len(students),
                "persist_directory": str(self.persist_directory), "embedding_model": EMBEDDING_MODEL}


chroma_manager = ChromaManager()
