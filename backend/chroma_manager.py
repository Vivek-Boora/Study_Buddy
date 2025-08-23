import os
import uuid
import shutil
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
import logging

import chromadb

from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MultiUserChromaManager:
    """
    Manages ChromaDB collections for multiple users with proper isolation.
    Each user gets their own collection and file storage directory.
    """
    
    def __init__(self, base_persist_dir: str = "../chroma_db", base_uploads_dir: str = "data/uploads"):
        self.base_persist_dir = base_persist_dir
        self.base_uploads_dir = base_uploads_dir
        self._ensure_directories()
        
        # Initialize ChromaDB client with modern configuration
        # We'll create separate clients for each user
        self.client = None  # Will be initialized per user
        
        # Initialize embeddings model
        try:
            self.embeddings = HuggingFaceEmbeddings(
                model_name="all-MiniLM-L6-v2",
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            logger.info("Embeddings model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load embeddings model: {e}")
            raise
    
    def _ensure_directories(self):
        """Create necessary directories if they don't exist."""
        os.makedirs(self.base_persist_dir, exist_ok=True)
        os.makedirs(self.base_uploads_dir, exist_ok=True)
        logger.info(f"Directories ensured: {self.base_persist_dir}, {self.base_uploads_dir}")
    
    def _get_user_upload_dir(self, user_id: str) -> str:
        """Get the upload directory for a specific user."""
        user_dir = os.path.join(self.base_uploads_dir, user_id)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir
    
    def _get_user_chroma_dir(self, user_id: str) -> str:
        """Get the ChromaDB persistence directory for a specific user."""
        user_chroma_dir = os.path.join(self.base_persist_dir, "users", user_id)
        os.makedirs(user_chroma_dir, exist_ok=True)
        return user_chroma_dir
    
    def _get_user_chroma_client(self, user_id: str):
        """Get a ChromaDB client for a specific user."""
        user_chroma_dir = self._get_user_chroma_dir(user_id)
        return chromadb.PersistentClient(path=user_chroma_dir)
    
    def _get_user_collection_name(self, user_id: str) -> str:
        """Generate collection name for a user."""
        # Since each user has their own ChromaDB instance, we can use a simple name
        return "documents"
    
    def create_or_get_user_collection(self, user_id: str) -> chromadb.api.models.Collection.Collection:
        """
        Create or return an existing ChromaDB collection for the given user.
        
        Args:
            user_id: Unique identifier for the user
            
        Returns:
            ChromaDB collection object
        """
        collection_name = self._get_user_collection_name(user_id)
        
        # Get user-specific ChromaDB client
        user_client = self._get_user_chroma_client(user_id)
        
        try:
            # Try to get existing collection
            collection = user_client.get_collection(name=collection_name)
            logger.info(f"Retrieved existing collection for user {user_id}")
        except Exception as e:
            # Handle any collection-related errors (collection not found, invalid, etc.)
            if "not found" in str(e).lower() or "does not exist" in str(e).lower():
                # Create new collection if it doesn't exist
                collection = user_client.create_collection(
                    name=collection_name,
                    metadata={
                        "user_id": user_id, 
                        "created_at": datetime.now().isoformat(),
                        "collection_type": "user_documents",
                        "embedding_model": "all-MiniLM-L6-v2"
                    }
                )
                logger.info(f"Created new collection '{collection_name}' for user {user_id}")
            else:
                # Re-raise if it's a different type of error
                raise
        
        return collection
    
    def _save_uploaded_file(self, user_id: str, file_path: str, original_filename: str) -> str:
        """
        Save uploaded file to user's directory with unique filename.
        
        Args:
            user_id: User identifier
            file_path: Temporary file path
            original_filename: Original filename from upload
            
        Returns:
            Path where file was saved
        """
        user_upload_dir = self._get_user_upload_dir(user_id)
        
        # Create unique filename to avoid conflicts
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_ext = os.path.splitext(original_filename)[1]
        safe_filename = f"{timestamp}_{original_filename}"
        final_path = os.path.join(user_upload_dir, safe_filename)
        
        # Copy file to user's directory
        shutil.copy2(file_path, final_path)
        logger.info(f"Saved file for user {user_id}: {final_path}")
        
        return final_path
    
    def _load_and_split_document(self, file_path: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[Document]:
        """
        Load a PDF or DOCX document and split it into chunks.
        
        Args:
            file_path: Path to the document
            chunk_size: Size of each text chunk
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of Document objects with chunks
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        
        file_ext = os.path.splitext(file_path)[1].lower()
        documents = []
        
        try:
            if file_ext == ".pdf":
                loader = PyPDFLoader(file_path)
                documents = loader.load()
                logger.info(f"Loaded PDF with {len(documents)} pages")
                
            elif file_ext in [".docx", ".doc"]:
                loader = Docx2txtLoader(file_path)
                documents = loader.load()
                logger.info(f"Loaded DOCX with {len(documents)} sections")
                
            else:
                raise ValueError(f"Unsupported file type: {file_ext}")
                
        except Exception as e:
            logger.error(f"Error loading document {file_path}: {e}")
            raise
        
        if not documents:
            raise ValueError(f"No content extracted from {file_path}")
        
        # Split documents into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        chunks = text_splitter.split_documents(documents)
        logger.info(f"Split document into {len(chunks)} chunks")
        
        return chunks
    
    def add_document(self, user_id: str, file_path: str, original_filename: str, 
                    chunk_size: int = 1000, chunk_overlap: int = 200) -> Dict[str, Any]:
        """
        Process and add a document to the user's collection.
        
        Args:
            user_id: User identifier
            file_path: Path to the uploaded file
            original_filename: Original filename
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
            
        Returns:
            Dictionary with processing results
        """
        try:
            # Save file to user's directory
            saved_file_path = self._save_uploaded_file(user_id, file_path, original_filename)
            
            # Load and split document
            chunks = self._load_and_split_document(saved_file_path, chunk_size, chunk_overlap)
            
            # Get user's collection
            collection = self.create_or_get_user_collection(user_id)
            
            # Prepare data for ChromaDB
            ids = [str(uuid.uuid4()) for _ in chunks]
            documents = [chunk.page_content for chunk in chunks]
            
            # Create metadata for each chunk
            metadatas = []
            for i, chunk in enumerate(chunks):
                metadata = {
                    "user_id": user_id,
                    "source": original_filename,
                    "saved_path": saved_file_path,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "uploaded_at": datetime.now().isoformat(),
                    "file_type": os.path.splitext(original_filename)[1].lower(),
                    "chunk_size": len(chunk.page_content),
                    "collection_name": collection.name,
                    "embedding_model": "all-MiniLM-L6-v2"
                }
                # Add any existing metadata from the chunk
                if hasattr(chunk, 'metadata') and chunk.metadata:
                    metadata.update(chunk.metadata)
                metadatas.append(metadata)
            
            # Generate embeddings
            logger.info(f"Generating embeddings for {len(chunks)} chunks...")
            embeddings = self.embeddings.embed_documents(documents)
            
            # Add to ChromaDB collection
            collection.add(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings
            )
            
            # ChromaDB PersistentClient automatically persists changes
            # No need to call persist() method
            
            logger.info(f"Successfully added {len(chunks)} chunks for user {user_id}")
            logger.info(f"Collection '{collection.name}' now contains {collection.count()} total chunks")
            
            return {
                "success": True,
                "user_id": user_id,
                "filename": original_filename,
                "chunks_added": len(chunks),
                "saved_path": saved_file_path,
                "collection_name": collection.name,
                "total_chunks_in_collection": collection.count(),
                "embedding_model": "all-MiniLM-L6-v2",
                "message": f"Document processed and added successfully"
            }
            
        except Exception as e:
            logger.error(f"Error adding document for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "filename": original_filename,
                "error": str(e),
                "message": f"Failed to process document: {str(e)}"
            }
    
    def query_user_collection(self, user_id: str, query_text: str, top_k: int = 5) -> Dict[str, Any]:
        """
        Query the user's collection and return relevant results.
        
        Args:
            user_id: User identifier
            query_text: Query text
            top_k: Number of results to return
            
        Returns:
            Dictionary with query results
        """
        try:
            # Get user's collection
            collection = self.create_or_get_user_collection(user_id)
            
            # Check if collection has any documents
            try:
                count = collection.count()
                if count == 0:
                    return {
                        "success": True,
                        "user_id": user_id,
                        "query": query_text,
                        "results": [],
                        "message": "No documents found in your collection"
                    }
            except Exception:
                # Some ChromaDB versions may not implement count()
                pass
            
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query_text)
            
            # Query the collection
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results
            documents = results.get("documents", [[]])[0] if results.get("documents") else []
            metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
            distances = results.get("distances", [[]])[0] if results.get("distances") else []
            
            # Format results
            formatted_results = []
            for i, (doc, meta, dist) in enumerate(zip(documents, metadatas, distances)):
                formatted_results.append({
                    "rank": i + 1,
                    "content": doc,
                    "metadata": meta,
                    "similarity_score": 1 - dist if dist is not None else None,
                    "source_file": meta.get("source", "Unknown"),
                    "chunk_index": meta.get("chunk_index", "Unknown"),
                    "user_id": meta.get("user_id", user_id)
                })
            
            logger.info(f"Query for user {user_id} returned {len(formatted_results)} results")
            
            return {
                "success": True,
                "user_id": user_id,
                "query": query_text,
                "results": formatted_results,
                "total_results": len(formatted_results),
                "collection_name": collection.name,
                "message": f"Found {len(formatted_results)} relevant results"
            }
            
        except Exception as e:
            logger.error(f"Error querying collection for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "query": query_text,
                "error": str(e),
                "message": f"Query failed: {str(e)}"
            }
    
    def get_user_documents(self, user_id: str) -> Dict[str, Any]:
        """
        Get list of documents uploaded by a user.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with user's document list
        """
        try:
            user_upload_dir = self._get_user_upload_dir(user_id)
            
            if not os.path.exists(user_upload_dir):
                return {
                    "success": True,
                    "user_id": user_id,
                    "documents": [],
                    "message": "No documents found"
                }
            
            documents = []
            for filename in os.listdir(user_upload_dir):
                file_path = os.path.join(user_upload_dir, filename)
                if os.path.isfile(file_path):
                    file_stat = os.stat(file_path)
                    documents.append({
                        "filename": filename,
                        "path": file_path,
                        "size_bytes": file_stat.st_size,
                        "uploaded_at": datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
                        "file_type": os.path.splitext(filename)[1].lower()
                    })
            
            return {
                "success": True,
                "user_id": user_id,
                "documents": documents,
                "total_documents": len(documents),
                "message": f"Found {len(documents)} documents"
            }
            
        except Exception as e:
            logger.error(f"Error getting documents for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Failed to get documents: {str(e)}"
            }
    
    def delete_user_document(self, user_id: str, filename: str) -> Dict[str, Any]:
        """
        Delete a specific document for a user.
        
        Args:
            user_id: User identifier
            filename: Name of file to delete
            
        Returns:
            Dictionary with deletion result
        """
        try:
            user_upload_dir = self._get_user_upload_dir(user_id)
            file_path = os.path.join(user_upload_dir, filename)
            
            if not os.path.exists(file_path):
                return {
                    "success": False,
                    "user_id": user_id,
                    "filename": filename,
                    "error": "File not found",
                    "message": "File does not exist"
                }
            
            # Remove file
            os.remove(file_path)
            
            # TODO: Also remove corresponding chunks from ChromaDB collection
            # This would require implementing a method to remove chunks by source file
            
            logger.info(f"Deleted file {filename} for user {user_id}")
            
            return {
                "success": True,
                "user_id": user_id,
                "filename": filename,
                "message": "Document deleted successfully"
            }
            
        except Exception as e:
            logger.error(f"Error deleting document {filename} for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "filename": filename,
                "error": str(e),
                "message": f"Failed to delete document: {str(e)}"
            }
    
    def get_collection_stats(self, user_id: str) -> Dict[str, Any]:
        """
        Get statistics about a user's collection including document count and chunk count.
        
        Args:
            user_id: User identifier
            
        Returns:
            Dictionary with collection statistics
        """
        try:
            collection = self.create_or_get_user_collection(user_id)
            
            # Get collection count
            try:
                count = collection.count()
            except Exception:
                count = "Unknown"
            
            # Get user documents
            user_docs = self.get_user_documents(user_id=user_id)
            
            return {
                "success": True,
                "user_id": user_id,
                "collection_name": collection.name,
                "total_chunks": count,
                "total_documents": user_docs.get("total_documents", 0),
                "documents": user_docs.get("documents", []),
                "embedding_model": "all-MiniLM-L6-v2",
                "message": "Collection statistics retrieved successfully"
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Failed to get collection statistics: {str(e)}"
            }
    
    def get_system_info(self) -> Dict[str, Any]:
        """
        Get system-wide information about all users and collections.
        
        Returns:
            Dictionary with system information
        """
        try:
            # Since we now have separate ChromaDB directories per user,
            # we need to scan the directory structure
            system_info = {
                "success": True,
                "total_collections": 0,
                "collections": [],
                "base_persist_dir": self.base_persist_dir,
                "base_uploads_dir": self.base_uploads_dir,
                "embedding_model": "all-MiniLM-L6-v2"
            }
            
            # Scan for user directories
            if os.path.exists(self.base_persist_dir):
                user_dirs = [d for d in os.listdir(self.base_persist_dir) 
                           if os.path.isdir(os.path.join(self.base_persist_dir, d)) and d.startswith("users")]
                
                for user_dir in user_dirs:
                    user_id = user_dir.replace("users/", "").replace("users\\", "")
                    try:
                        user_client = self._get_user_chroma_client(user_id)
                        collections = user_client.list_collections()
                        
                        for collection in collections:
                            try:
                                count = collection.count()
                                system_info["collections"].append({
                                    "name": collection.name,
                                    "user_id": user_id,
                                    "metadata": collection.metadata,
                                    "count": count
                                })
                                system_info["total_collections"] += 1
                            except Exception:
                                system_info["collections"].append({
                                    "name": collection.name,
                                    "user_id": user_id,
                                    "metadata": collection.metadata,
                                    "count": "Unknown"
                                })
                                system_info["total_collections"] += 1
                    except Exception as e:
                        logger.warning(f"Could not access collections for user {user_id}: {e}")
            
            return system_info
            
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to get system information: {str(e)}"
            }

# Create a global instance
chroma_manager = MultiUserChromaManager()

# Convenience functions for backward compatibility
def create_or_get_user_collection(user_id: str):
    """Backward compatibility function."""
    return chroma_manager.create_or_get_user_collection(user_id)

def add_document(user_id: str, file_path: str, original_filename: str, **kwargs):
    """Backward compatibility function."""
    return chroma_manager.add_document(user_id, file_path, original_filename, **kwargs)

def query_user_collection(user_id: str, query_text: str, top_k: int = 5):
    """Backward compatibility function."""
    return chroma_manager.query_user_collection(user_id, query_text, top_k)

# Export the main class and convenience functions
__all__ = [
    "MultiUserChromaManager", 
    "chroma_manager",
    "create_or_get_user_collection", 
    "add_document", 
    "query_user_collection"
]
