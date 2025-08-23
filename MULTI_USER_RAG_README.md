# 🚀 Multi-User RAG System with ChromaDB

A robust, production-ready RAG (Retrieval-Augmented Generation) system that supports multiple users with complete data isolation. Each user gets their own ChromaDB collection and file storage directory.

## 🏗️ Architecture Overview

```
Study_Buddy/
├── backend/
│   ├── chroma_manager.py      # Core ChromaDB management
│   ├── api_chroma.py          # FastAPI backend
│   └── ...
├── data/
│   └── uploads/               # User document storage
│       ├── user1/             # User-specific directories
│       ├── user2/
│       └── ...
├── chroma_db/                 # ChromaDB persistence
└── app/
    └── streamlit_app.py       # Frontend interface
```

## 🔑 Key Features

### ✅ **Complete User Isolation**
- Each user has a separate ChromaDB collection (`user_{user_id}_collection`)
- Documents stored in user-specific directories (`data/uploads/{user_id}/`)
- Queries only return results from the user's own documents
- No cross-user data leakage

### 📁 **Smart File Organization**
- Files saved with timestamps to avoid conflicts: `{timestamp}_{filename}`
- Automatic directory creation for new users
- Support for PDF, DOCX, and DOC files
- Comprehensive metadata tracking

### 🧠 **Advanced Document Processing**
- Automatic text extraction from PDFs and DOCX files
- Intelligent text chunking with configurable overlap
- Sentence transformer embeddings (all-MiniLM-L6-v2)
- Vector similarity search with configurable top-k results

### 🚀 **Production-Ready API**
- FastAPI backend with comprehensive error handling
- Async file upload processing
- Health check endpoints
- Detailed logging and monitoring

## 🛠️ Installation & Setup

### 1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

### 2. **Start Backend Server**
```bash
cd backend
python api_chroma.py
```
Server runs on `http://localhost:8000`

### 3. **Start Frontend**
```bash
cd app
streamlit run streamlit_app.py
```
Frontend runs on `http://localhost:8501`

## 📚 API Endpoints

### **Document Management**
- `POST /users/{user_id}/upload` - Upload and process documents
- `GET /users/{user_id}/documents` - List user's documents
- `DELETE /users/{user_id}/documents/{filename}` - Delete specific document

### **Query & Search**
- `POST /users/{user_id}/query` - Search user's collection
- `GET /users/{user_id}/stats` - Get collection statistics

### **System**
- `GET /health` - Health check
- `GET /docs` - Interactive API documentation

## 💻 Usage Examples

### **Python Client Usage**

```python
from backend.chroma_manager import MultiUserChromaManager

# Initialize manager
manager = MultiUserChromaManager()

# Add document for user
result = manager.add_document(
    user_id="john_doe",
    file_path="/path/to/document.pdf",
    original_filename="machine_learning_notes.pdf"
)

# Query user's collection
results = manager.query_user_collection(
    user_id="john_doe",
    query_text="What is machine learning?",
    top_k=5
)

# Get user's documents
docs = manager.get_user_documents(user_id="john_doe")

# Get collection statistics
stats = manager.get_collection_stats(user_id="john_doe")
```

### **HTTP API Usage**

```bash
# Upload document
curl -X POST "http://localhost:8000/users/john_doe/upload" \
  -F "file=@document.pdf" \
  -F "chunk_size=1000" \
  -F "chunk_overlap=200"

# Query collection
curl -X POST "http://localhost:8000/users/john_doe/query" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is machine learning?", "top_k": 5}'

# Get user documents
curl "http://localhost:8000/users/john_doe/documents"

# Get collection stats
curl "http://localhost:8000/users/john_doe/stats"
```

## 🔒 Security & Data Isolation

### **User Isolation Mechanisms**
1. **Collection Separation**: Each user gets `user_{user_id}_collection`
2. **Directory Isolation**: Files stored in `data/uploads/{user_id}/`
3. **Query Scoping**: All queries limited to user's own collection
4. **Metadata Filtering**: User ID embedded in every document chunk

### **File Security**
- Files saved with unique timestamps to prevent conflicts
- Original filenames preserved in metadata
- Temporary files automatically cleaned up
- No cross-user file access

## 📊 Data Flow

```
User Upload → File Validation → Save to User Directory → 
Text Extraction → Chunking → Embedding Generation → 
ChromaDB Storage → User Collection
```

```
User Query → Query Embedding → Collection Search → 
Result Filtering → User-Specific Results
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
python test_chroma_system.py
```

This tests:
- Multi-user document upload
- Collection isolation
- Query functionality
- Document management
- Statistics retrieval

## 🔧 Configuration

### **ChromaDB Settings**
```python
# In chroma_manager.py
settings = Settings(
    chroma_db_impl="duckdb+parquet",
    persist_directory="chroma_db",
    anonymized_telemetry=False
)
```

### **Embedding Model**
```python
embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2",
    model_kwargs={'device': 'cpu'},
    encode_kwargs={'normalize_embeddings': True}
)
```

### **Chunking Parameters**
```python
# Default values (configurable per upload)
chunk_size = 1000      # Characters per chunk
chunk_overlap = 200    # Overlap between chunks
```

## 📈 Performance Considerations

### **Optimization Tips**
1. **Batch Processing**: Process multiple documents in batches
2. **Embedding Caching**: Reuse embeddings for similar content
3. **Collection Management**: Regular cleanup of unused collections
4. **File Size Limits**: Consider chunk size vs. memory usage

### **Scalability Features**
- Separate collections per user (horizontal scaling)
- Configurable chunk sizes for different document types
- Efficient vector similarity search
- Persistent storage with ChromaDB

## 🚨 Error Handling

### **Common Error Scenarios**
- **File Type Unsupported**: Only PDF, DOCX, DOC supported
- **Empty Documents**: Automatic validation of extracted content
- **Collection Errors**: Graceful fallback and recreation
- **Embedding Failures**: Comprehensive error logging

### **Error Response Format**
```json
{
  "success": false,
  "user_id": "user123",
  "error": "Error description",
  "message": "User-friendly error message"
}
```

## 🔄 Migration & Updates

### **Backward Compatibility**
- Legacy functions maintained for existing code
- Gradual migration to new class-based system
- Comprehensive logging for debugging

### **Data Migration**
- Existing collections automatically detected
- New metadata fields added seamlessly
- No data loss during updates

## 🤝 Contributing

### **Code Structure**
- `MultiUserChromaManager`: Core functionality
- `chroma_manager`: Global instance and convenience functions
- `api_chroma.py`: FastAPI endpoints
- `test_chroma_system.py`: Comprehensive testing

### **Adding New Features**
1. Extend `MultiUserChromaManager` class
2. Add corresponding API endpoints
3. Update test suite
4. Document new functionality

## 📞 Support & Troubleshooting

### **Common Issues**
1. **Import Errors**: Ensure all dependencies installed
2. **File Permissions**: Check directory write permissions
3. **Memory Issues**: Adjust chunk sizes for large documents
4. **Collection Errors**: Verify ChromaDB installation

### **Debug Mode**
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 🎯 Future Enhancements

### **Planned Features**
- [ ] Document versioning
- [ ] Advanced search filters
- [ ] Batch document processing
- [ ] User authentication integration
- [ ] Document sharing between users
- [ ] Advanced analytics and insights

### **Performance Improvements**
- [ ] Async document processing
- [ ] Embedding model optimization
- [ ] Caching layer implementation
- [ ] Database connection pooling

---

## 🏆 Summary

This multi-user RAG system provides:

✅ **Complete user isolation** with separate collections and directories  
✅ **Robust document processing** supporting PDF, DOCX, and DOC  
✅ **Production-ready API** with comprehensive error handling  
✅ **Scalable architecture** ready for enterprise deployment  
✅ **Comprehensive testing** and documentation  

Perfect for applications requiring secure, multi-tenant document search and retrieval with AI-powered insights! 🚀
