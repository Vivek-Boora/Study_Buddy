import os
import logging
from typing import Optional, Dict
from datetime import datetime

from fastapi import FastAPI, File, HTTPException, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from chroma_manager import chroma_manager
from conversation_manager import conversation_manager
import orchestrator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="StudyBuddy Multi-User RAG API", version="1.0.0")

class QueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = 5
    mode: Optional[str] = "simple"  # "simple", "easy", "medium", "hard"

class UserStatsResponse(BaseModel):
    user_id: str
    total_documents: int
    total_chunks: int
    documents: list

class ConversationRequest(BaseModel):
    title: Optional[str] = None
    context: Optional[str] = None

class MessageRequest(BaseModel):
    content: str
    message_type: str = "user"  # user, assistant, system
    metadata: Optional[Dict] = None

@app.post("/users/{user_id}/upload")
async def upload_document(
    user_id: str, 
    file: UploadFile = File(...),
    chunk_size: int = Form(1000),
    chunk_overlap: int = Form(200)
):
    """
    Accept a PDF or DOCX upload and add it to the user's Chroma collection.
    
    This endpoint:
    1. Saves the uploaded file under `data/uploads/{user_id}/`
    2. Converts it to text chunks
    3. Generates embeddings
    4. Stores in user's isolated ChromaDB collection
    """
    
    # Validate file type
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")
    
    if not file.filename.lower().endswith(('.pdf', '.docx', '.doc')):
        raise HTTPException(
            status_code=400, 
            detail="Only .pdf, .docx, and .doc files are supported"
        )
    
    try:
        # Create temporary file
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp_file:
            # Read uploaded file content
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        # Process document using ChromaDB manager
        result = chroma_manager.add_document(
            user_id=user_id,
            file_path=tmp_file_path,
            original_filename=file.filename,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap
        )
        
        # Clean up temporary file
        try:
            os.unlink(tmp_file_path)
        except:
            pass
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": "Document uploaded and processed successfully",
                    "user_id": user_id,
                    "filename": file.filename,
                    "chunks_added": result["chunks_added"],
                    "collection_name": result["collection_name"],
                    "uploaded_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500, 
                detail=f"Failed to process document: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@app.post("/users/{user_id}/query")
async def query_user_collection(user_id: str, body: QueryRequest):
    """
    Query the given user's collection and return nearest chunks.
    
    This endpoint only returns results from the specific user's documents,
    ensuring complete data isolation between users.
    """
    try:
        result = chroma_manager.query_user_collection(
            user_id=user_id,
            query_text=body.query,
            top_k=body.top_k
        )

        if result["success"]:
            # Log the query for analytics
            try:
                conversation_manager.log_document_query(
                    user_id=user_id,
                    query=body.query,
                    results=result["results"]
                )
            except Exception as e:
                logger.warning(f"Failed to log query: {e}")

            # Build simple context from top results for LLM refinement
            top_results = result.get("results", [])[:5]
            context_parts = []
            for idx, r in enumerate(top_results):
                content = r.get("content", "")
                source = r.get("source_file") or r.get("metadata", {}).get("source", "unknown")
                context_parts.append(f"Section {idx+1} (source={source}):\n{content}")

            if context_parts:
                separator = '\n\n'
                enhanced_query = (
                    f"Based on the following document content retrieved through vector search, answer the question: {body.query}\n\n"
                    f"Document Content:\n{separator.join(context_parts)}\n\n"
                    "Instructions: Use ONLY the information from the document content above. If the documents do not contain the answer, say so. Be concise but specific."
                )
            else:
                enhanced_query = body.query

            # Call orchestrator to refine/format the answer using the LLM agents
            try:
                llm_response = orchestrator.process_study_query(enhanced_query, context={"mode": body.mode})
            except Exception as e:
                logger.error(f"Orchestrator error: {e}")
                llm_response = {"answer": None, "error": str(e)}

            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "query": body.query,
                    "results": result["results"],
                    "total_results": result.get("total_results", len(result.get("results", []))),
                    "llm_answer": llm_response,
                    "queried_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Query failed: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

@app.post("/users/{user_id}/query/multilevel")
async def query_user_collection_multilevel(user_id: str, body: QueryRequest):
    """
    Query the given user's collection and return multilevel (easy/medium/hard) answer.
    
    This endpoint returns results from the specific user's documents with 3-level depth explanations.
    """
    try:
        result = chroma_manager.query_user_collection(
            user_id=user_id,
            query_text=body.query,
            top_k=body.top_k
        )

        if result["success"]:
            # Log the query for analytics
            try:
                conversation_manager.log_document_query(
                    user_id=user_id,
                    query=body.query,
                    results=result["results"]
                )
            except Exception as e:
                logger.warning(f"Failed to log query: {e}")

            # Build simple context from top results for LLM refinement
            top_results = result.get("results", [])[:5]
            context_parts = []
            for idx, r in enumerate(top_results):
                content = r.get("content", "")
                source = r.get("source_file") or r.get("metadata", {}).get("source", "unknown")
                context_parts.append(f"Section {idx+1} (source={source}):\n{content}")

            if context_parts:
                separator = '\n\n'
                enhanced_query = (
                    f"Based on the following document content retrieved through vector search, answer the question: {body.query}\n\n"
                    f"Document Content:\n{separator.join(context_parts)}\n\n"
                    "Instructions: Use ONLY the information from the document content above. If the documents do not contain the answer, say so. Be concise but specific."
                )
            else:
                enhanced_query = body.query

            # Call orchestrator to refine/format the answer using the LLM agents with multilevel mode
            try:
                llm_response = orchestrator.process_study_query(enhanced_query, context={"mode": "easy"})
            except Exception as e:
                logger.error(f"Orchestrator error: {e}")
                llm_response = {"answer": None, "error": str(e)}

            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "query": body.query,
                    "results": result["results"],
                    "total_results": result.get("total_results", len(result.get("results", []))),
                    "llm_answer": llm_response,
                    "queried_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Query failed: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

@app.get("/users/{user_id}/documents")
async def get_user_documents(user_id: str):
    """
    Get list of documents uploaded by a specific user.
    """
    try:
        result = chroma_manager.get_user_documents(user_id=user_id)
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "documents": result["documents"],
                    "total_documents": result["total_documents"],
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to get documents: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get documents: {str(e)}")

@app.get("/users/{user_id}/stats")
async def get_user_collection_stats(user_id: str):
    """
    Get statistics about a user's collection including document count and chunk count.
    """
    try:
        result = chroma_manager.get_collection_stats(user_id=user_id)
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "collection_name": result["collection_name"],
                    "total_chunks": result["total_chunks"],
                    "total_documents": result["total_documents"],
                    "documents": result["documents"],
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to get collection stats: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get collection stats: {str(e)}")

@app.delete("/users/{user_id}/documents/{filename}")
async def delete_user_document(user_id: str, filename: str):
    """
    Delete a specific document for a user.
    """
    try:
        result = chroma_manager.delete_user_document(user_id=user_id, filename=filename)
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "filename": filename,
                    "deleted_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=404 if "not found" in result.get("error", "").lower() else 500,
                detail=result.get("message", "Failed to delete document")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete document: {str(e)}")

# ---------------- CONVERSATION MANAGEMENT ENDPOINTS ---------------- #

@app.post("/users/{user_id}/conversations")
async def start_conversation(user_id: str, body: ConversationRequest):
    """
    Start a new conversation for a user.
    """
    try:
        result = conversation_manager.start_conversation(
            user_id=user_id,
            title=body.title,
            context=body.context
        )
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "conversation_id": result["conversation_id"],
                    "session_id": result["session_id"],
                    "user_id": user_id,
                    "title": result["title"],
                    "created_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to start conversation: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start conversation: {str(e)}")

@app.post("/users/{user_id}/conversations/{conversation_id}/messages")
async def add_message(user_id: str, conversation_id: str, body: MessageRequest):
    """
    Add a message to a conversation.
    """
    try:
        result = conversation_manager.add_message(
            conversation_id=conversation_id,
            user_id=user_id,
            message_type=body.message_type,
            content=body.content,
            metadata=body.metadata
        )
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "message_id": result["message_id"],
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "message_type": body.message_type,
                    "timestamp": result["timestamp"].isoformat(),
                    "created_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=400 if "not found" in result.get("error", "").lower() else 500,
                detail=result.get("message", "Failed to add message")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add message: {str(e)}")

@app.get("/users/{user_id}/conversations")
async def get_user_conversations(user_id: str, limit: int = 50):
    """
    Get all conversations for a user.
    """
    try:
        result = conversation_manager.get_conversation_history(
            user_id=user_id,
            limit=limit
        )
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "user_id": user_id,
                    "conversations": result["conversations"],
                    "total_conversations": result["total_conversations"],
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to get conversations: {result.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversations: {str(e)}")

@app.get("/users/{user_id}/conversations/{conversation_id}")
async def get_conversation_history(user_id: str, conversation_id: str, limit: int = 50):
    """
    Get conversation history with messages.
    """
    try:
        result = conversation_manager.get_conversation_history(
            user_id=user_id,
            conversation_id=conversation_id,
            limit=limit
        )
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "conversation": result["conversation"],
                    "messages": result["messages"],
                    "total_messages": result["total_messages"],
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=404 if "not found" in result.get("error", "").lower() else 500,
                detail=result.get("message", "Failed to get conversation history")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get conversation history: {str(e)}")

@app.post("/users/{user_id}/conversations/{conversation_id}/close")
async def close_conversation(user_id: str, conversation_id: str):
    """
    Close a conversation.
    """
    try:
        result = conversation_manager.close_conversation(
            conversation_id=conversation_id,
            user_id=user_id
        )
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "closed_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=404 if "not found" in result.get("error", "").lower() else 500,
                detail=result.get("message", "Failed to close conversation")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to close conversation: {str(e)}")

@app.get("/users/{user_id}/analytics")
async def get_user_analytics(user_id: str):
    """
    Get analytics for a specific user.
    """
    try:
        result = conversation_manager.get_user_analytics(user_id=user_id)
        
        if result["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": result["message"],
                    "analytics": result["analytics"],
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=404 if "not found" in result.get("error", "").lower() else 500,
                detail=result.get("message", "Failed to get user analytics")
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get user analytics: {str(e)}")

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/system/info")
async def get_system_info():
    """
    Get system-wide information about all users and collections.
    Useful for monitoring and debugging.
    """
    try:
        system_info = chroma_manager.get_system_info()
        
        if system_info["success"]:
            return JSONResponse(
                status_code=200,
                content={
                    "message": "System information retrieved successfully",
                    "system_info": system_info,
                    "retrieved_at": datetime.now().isoformat()
                }
            )
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to get system info: {system_info.get('error', 'Unknown error')}"
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get system info: {str(e)}")

@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "StudyBuddy Multi-User RAG API",
        "version": "1.0.0",
        "endpoints": {
            "document_management": {
                "upload": "/users/{user_id}/upload",
                "documents": "/users/{user_id}/documents",
                "delete": "/users/{user_id}/documents/{filename}"
            },
            "search": {
                "query": "/users/{user_id}/query",
                "query_multilevel": "/users/{user_id}/query/multilevel"
            },
            "analytics": {
                "stats": "/users/{user_id}/stats",
                "analytics": "/users/{user_id}/analytics"
            },
            "conversations": {
                "start": "/users/{user_id}/conversations",
                "list": "/users/{user_id}/conversations",
                "history": "/users/{user_id}/conversations/{conversation_id}",
                "add_message": "/users/{user_id}/conversations/{conversation_id}/messages",
                "close": "/users/{user_id}/conversations/{conversation_id}/close"
            },
            "system": {
                "health": "/health",
                "system_info": "/system/info",
                "docs": "/docs"
            }
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
