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
                            LIBRARY_COLLECTION, TOP_K, UPLOAD_DIR)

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

    def _library_store(self) -> Optional[Chroma]:
        try:
            self.client.get_collection(LIBRARY_COLLECTION)
        except Exception:
            return None
        if LIBRARY_COLLECTION not in self._stores:
            self._stores[LIBRARY_COLLECTION] = Chroma(
                client=self.client, collection_name=LIBRARY_COLLECTION, embedding_function=self.embeddings)
        return self._stores[LIBRARY_COLLECTION]

    @staticmethod
    def _where(sources: Optional[List[str]]):
        if not sources:
            return None
        return {"source_file": sources[0]} if len(sources) == 1 else {"source_file": {"$in": sources}}

    def add_library_document(self, file_path: str, filename: str) -> Dict[str, Any]:
        """Index a file into the shared, read-only Library (replaces an existing copy with that name)."""
        src = Path(file_path)
        pages = [p for p in self._load(src) if p.page_content and p.page_content.strip()]
        if not pages:
            return {"success": False, "error": "No extractable text found."}
        col = self.client.get_or_create_collection(
            LIBRARY_COLLECTION, metadata={"hnsw:space": "cosine", "type": "shared_library"})
        existing = col.get(where={"source_file": filename}, include=[])["ids"]
        if existing:
            col.delete(ids=existing)

        lib_dir = UPLOAD_DIR / LIBRARY_COLLECTION
        lib_dir.mkdir(parents=True, exist_ok=True)
        if src.resolve() != (lib_dir / filename).resolve():
            shutil.copyfile(src, lib_dir / filename)

        chunks = self.splitter.split_documents(pages)
        doc_id = hashlib.sha1(f"library:{filename}".encode()).hexdigest()[:16]
        uploaded_at = datetime.now().isoformat(timespec="seconds")
        for i, chunk in enumerate(chunks):
            page = chunk.metadata.get("page")
            chunk.metadata = {"document_id": doc_id, "source_file": filename, "chunk_index": i,
                              "page": int(page) + 1 if isinstance(page, int) else 0,
                              "uploaded_at": uploaded_at, "shared": True}
        store = self._library_store()
        ids = [f"lib-{doc_id}-{i}" for i in range(len(chunks))]
        for start in range(0, len(chunks), 256):
            store.add_documents(chunks[start:start + 256], ids=ids[start:start + 256])
        return {"success": True, "filename": filename, "pages": len(pages), "chunks_added": len(chunks),
                "replaced_chunks": len(existing)}

    def query_user_collection(self, user_id: str, query: str, top_k: int = TOP_K,
                              sources: Optional[List[str]] = None) -> Dict[str, Any]:
        """Search the student's own notes and the shared Library together, best matches first."""
        stores = []
        own = self._raw_collection(user_id)
        if own is not None and own.count():
            stores.append((self._store(user_id), False))
        library = self._library_store()
        if library is not None:
            stores.append((library, True))
        if not stores:
            return {"success": True, "results": [], "message": "No documents uploaded yet."}

        hits = []
        for store, shared in stores:
            try:
                found = store.similarity_search_with_relevance_scores(query, k=top_k, filter=self._where(sources))
            except Exception:
                found = []  # e.g. the filter names only files that live in the other collection
            hits.extend((doc, score, shared) for doc, score in found)
        hits.sort(key=lambda h: h[1], reverse=True)

        results = [
            {
                "content": doc.page_content,
                "source_file": doc.metadata.get("source_file", "unknown"),
                "page": doc.metadata.get("page", 0),
                "chunk_index": doc.metadata.get("chunk_index", 0),
                "similarity_score": round(float(score), 4),
                "shared": shared,
                "metadata": doc.metadata,
            }
            for doc, score, shared in hits[:top_k]
        ]
        return {"success": True, "results": results, "message": f"Found {len(results)} chunks."}

    def sample_chunks(self, user_id: str, n: int = 30, sources: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Evenly spaced chunks across the student's own notes (or the Library if they have none).
        Used when the request names no topic, e.g. 'quiz me on my notes', where a vector search has
        nothing specific to match."""
        own = self._raw_collection(user_id)
        if own is not None and own.count():
            col, shared = own, False
        else:
            try:
                col, shared = self.client.get_collection(LIBRARY_COLLECTION), True
            except Exception:
                return []
        got = col.get(include=["documents", "metadatas"], where=self._where(sources))
        rows = sorted(zip(got["documents"], got["metadatas"]),
                      key=lambda r: (r[1].get("source_file", ""), r[1].get("chunk_index", 0)))
        if not rows:
            return []
        step = max(1, len(rows) // n)
        return [{"content": doc, "source_file": meta.get("source_file", "unknown"), "page": meta.get("page", 0),
                 "chunk_index": meta.get("chunk_index", 0), "similarity_score": 1.0, "shared": shared,
                 "metadata": meta}
                for doc, meta in rows[::step][:n]]

    def has_documents(self, user_id: str) -> bool:
        col = self._raw_collection(user_id)
        return bool(col and col.count()) or bool(self._library_collection_count())

    def _library_collection_count(self) -> int:
        try:
            return self.client.get_collection(LIBRARY_COLLECTION).count()
        except Exception:
            return 0

    @staticmethod
    def _summarize(col, shared: bool) -> List[Dict[str, Any]]:
        docs: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        if col is not None and col.count():
            for m in col.get(include=["metadatas"])["metadatas"]:
                name = m.get("source_file", "unknown")
                d = docs.setdefault(name, {"filename": name, "chunks": 0, "pages": 0, "shared": shared,
                                           "uploaded_at": m.get("uploaded_at", "")})
                d["chunks"] += 1
                d["pages"] = max(d["pages"], int(m.get("page", 0) or 0))
        return sorted(docs.values(), key=lambda d: d["uploaded_at"], reverse=True)

    def get_user_documents(self, user_id: str) -> Dict[str, Any]:
        """The student's own documents first, then the shared Library (read-only)."""
        try:
            library = self.client.get_collection(LIBRARY_COLLECTION)
        except Exception:
            library = None
        documents = self._summarize(self._raw_collection(user_id), False) + self._summarize(library, True)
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
