"""Central configuration for Study Buddy (read once from environment / .env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

GROQ_API_KEY = (os.getenv("GROQ_API_KEY") or "").strip()
# Groq retired the llama3-* models; gpt-oss is the current general-purpose family.
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_FAST_MODEL = os.getenv("GROQ_FAST_MODEL", "openai/gpt-oss-20b")

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

CHROMA_DIR = Path(os.getenv("CHROMA_DIR", ROOT_DIR / "chroma_db"))
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT_DIR / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
MEMORY_DB = DATA_DIR / "graph_memory.sqlite"      # LangGraph checkpointer
CONVERSATION_DB = DATA_DIR / "conversations.sqlite"  # used when MongoDB is unavailable

# Shared, read-only collection every student's search also covers (e.g. the department syllabus).
LIBRARY_COLLECTION = os.getenv("LIBRARY_COLLECTION", "library")

# Browser origins allowed to call the API directly (the Vite dev server proxies, so it needs none).
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

MONGO_URI =(os.getenv("MONGO_URI") or "").strip()
MONGO_DB = os.getenv("MONGO_DB", "study_buddy")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
TOP_K = int(os.getenv("TOP_K", "6"))
# Chunks scoring below this relevance are treated as "not in your notes".
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", "0.35"))
HISTORY_TURNS = int(os.getenv("HISTORY_TURNS", "6"))

API_URL = os.getenv("STUDY_BUDDY_API", "http://localhost:8000")

for _d in (CHROMA_DIR, DATA_DIR, UPLOAD_DIR):
    _d.mkdir(parents=True, exist_ok=True)
