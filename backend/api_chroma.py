"""
Study Buddy REST API (FastAPI).

Run from the project root:
    uvicorn backend.api_chroma:app --port 8000
"""
import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from agents.personalization_agent import PersonalizationAgent
from backend.chroma_manager import SUPPORTED_EXTENSIONS, chroma_manager
from backend.config import GROQ_API_KEY, GROQ_MODEL
from backend.conversation_manager import conversation_manager
from backend.graph import forget_conversation, run_study_graph, study_graph

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("study_buddy.api")

app = FastAPI(title="Study Buddy API", version="2.0.0",
              description="LangChain + LangGraph multi-agent study assistant")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

MAX_UPLOAD_MB = 25


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[str] = None
    mode: str = "standard"
    use_documents: bool = True
    sources: Optional[List[str]] = None


class QueryRequest(BaseModel):
    query: str
    top_k: int = 5


class ConversationRequest(BaseModel):
    title: Optional[str] = None


@app.get("/")
def root():
    return {"name": "Study Buddy API", "version": app.version, "docs": "/docs"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "llm": {"provider": "groq", "model": GROQ_MODEL, "configured": bool(GROQ_API_KEY)},
        "vector_store": chroma_manager.get_system_info(),
        "conversation_store": conversation_manager.backend,
        "modes": PersonalizationAgent.available_modes(),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


@app.get("/graph")
def graph_diagram():
    """Mermaid source of the LangGraph workflow (paste into mermaid.live to view)."""
    return {"mermaid": study_graph.get_graph().draw_mermaid()}


# ---------------- documents ---------------- #
@app.post("/users/{user_id}/upload")
async def upload_document(user_id: str, file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    ext = Path(filename).suffix.lower()
    if not filename or ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(400, f"Supported file types: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
    content = await file.read()
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File is larger than {MAX_UPLOAD_MB} MB.")

    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(content)
        tmp_path = tmp.name
    try:
        result = chroma_manager.add_document(user_id, tmp_path, filename)
    finally:
        os.unlink(tmp_path)
    if not result["success"]:
        raise HTTPException(422, result["error"])
    return result


@app.get("/users/{user_id}/documents")
def list_documents(user_id: str):
    return chroma_manager.get_user_documents(user_id)


@app.delete("/users/{user_id}/documents/{filename}")
def delete_document(user_id: str, filename: str):
    result = chroma_manager.delete_user_document(user_id, filename)
    if not result["success"]:
        raise HTTPException(404, result["error"])
    return result


@app.post("/users/{user_id}/query")
def search_documents(user_id: str, body: QueryRequest):
    """Raw semantic search over the student's documents (no LLM)."""
    return chroma_manager.query_user_collection(user_id, body.query, top_k=body.top_k)


@app.get("/users/{user_id}/stats")
def stats(user_id: str):
    return chroma_manager.get_collection_stats(user_id)


# ---------------- chat ---------------- #
@app.post("/users/{user_id}/chat")
def chat(user_id: str, body: ChatRequest):
    if not GROQ_API_KEY:
        raise HTTPException(503, "GROQ_API_KEY is not configured on the server.")
    conversation_id = body.conversation_id or conversation_manager.create_conversation(user_id)["conversation_id"]
    conversation_manager.add_message(user_id, conversation_id, "user", body.message, {"mode": body.mode})
    try:
        result = run_study_graph(user_id, body.message, conversation_id, mode=body.mode,
                                 use_documents=body.use_documents, sources=body.sources)
    except Exception as e:
        logger.exception("graph failed")
        raise HTTPException(502, f"The AI service failed: {e}")
    meta = {k: result[k] for k in ("route", "mode", "trace", "citations", "corrections", "elapsed_sec")}
    conversation_manager.add_message(user_id, conversation_id, "assistant", result["answer"], meta)
    return {"conversation_id": conversation_id, **result}


@app.get("/users/{user_id}/conversations")
def list_conversations(user_id: str, limit: int = 50):
    return {"conversations": conversation_manager.list_conversations(user_id, limit)}


@app.post("/users/{user_id}/conversations")
def create_conversation(user_id: str, body: ConversationRequest):
    return conversation_manager.create_conversation(user_id, body.title)


@app.get("/users/{user_id}/conversations/{conversation_id}")
def get_conversation(user_id: str, conversation_id: str):
    return {"conversation_id": conversation_id,
            "messages": conversation_manager.get_messages(user_id, conversation_id)}


@app.delete("/users/{user_id}/conversations/{conversation_id}")
def delete_conversation(user_id: str, conversation_id: str):
    if not conversation_manager.delete_conversation(user_id, conversation_id):
        raise HTTPException(404, "Conversation not found.")
    forget_conversation(user_id, conversation_id)
    return {"deleted": conversation_id}


@app.get("/users/{user_id}/analytics")
def analytics(user_id: str):
    return {**conversation_manager.analytics(user_id), **chroma_manager.get_collection_stats(user_id)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.api_chroma:app", host="127.0.0.1", port=8000)
