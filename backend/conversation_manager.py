"""
Chat history storage for the UI (list of chats, messages, analytics).

Uses MongoDB when MONGO_URI is reachable; otherwise falls back to a local SQLite file so the
app always runs. (The LLM's working memory lives separately in the LangGraph checkpointer.)
"""
import json
import logging
import sqlite3
import threading
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from backend.config import CONVERSATION_DB, MONGO_DB, MONGO_URI

logger = logging.getLogger(__name__)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def new_conversation_id() -> str:
    return uuid.uuid4().hex[:12]


def _title_from(text: str) -> str:
    text = " ".join(text.split())
    return text[:48] + ("…" if len(text) > 48 else "")


class SQLiteConversationStore:
    backend = "sqlite"

    def __init__(self, path=CONVERSATION_DB):
        self.conn = sqlite3.connect(str(path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.Lock()
        with self.lock:
            self.conn.executescript("""
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY, user_id TEXT NOT NULL, title TEXT,
                    created_at TEXT, updated_at TEXT, message_count INTEGER DEFAULT 0);
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, conversation_id TEXT, user_id TEXT,
                    role TEXT, content TEXT, metadata TEXT, timestamp TEXT);
                CREATE INDEX IF NOT EXISTS ix_conv_user ON conversations(user_id, updated_at);
                CREATE INDEX IF NOT EXISTS ix_msg_conv ON messages(conversation_id, id);
            """)

    def create_conversation(self, user_id: str, title: Optional[str] = None,
                            conversation_id: Optional[str] = None) -> Dict[str, Any]:
        conv = {"conversation_id": conversation_id or new_conversation_id(), "user_id": user_id,
                "title": title or "New chat", "created_at": _now(), "updated_at": _now(), "message_count": 0}
        with self.lock:
            self.conn.execute("INSERT INTO conversations VALUES (:conversation_id,:user_id,:title,"
                              ":created_at,:updated_at,:message_count)", conv)
            self.conn.commit()
        return conv

    def list_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        with self.lock:
            rows = self.conn.execute("SELECT * FROM conversations WHERE user_id=? ORDER BY updated_at DESC "
                                     "LIMIT ?", (user_id, limit)).fetchall()
        return [dict(r) for r in rows]

    def add_message(self, user_id: str, conversation_id: str, role: str, content: str,
                    metadata: Optional[Dict] = None) -> None:
        with self.lock:
            self.conn.execute("INSERT INTO messages (conversation_id,user_id,role,content,metadata,timestamp) "
                              "VALUES (?,?,?,?,?,?)",
                              (conversation_id, user_id, role, content, json.dumps(metadata or {}), _now()))
            self.conn.execute("UPDATE conversations SET updated_at=?, message_count=message_count+1, "
                              "title=CASE WHEN title='New chat' AND ?='user' THEN ? ELSE title END "
                              "WHERE conversation_id=? AND user_id=?",
                              (_now(), role, _title_from(content), conversation_id, user_id))
            self.conn.commit()

    def get_messages(self, user_id: str, conversation_id: str) -> List[Dict[str, Any]]:
        with self.lock:
            rows = self.conn.execute("SELECT role,content,metadata,timestamp FROM messages WHERE user_id=? "
                                     "AND conversation_id=? ORDER BY id", (user_id, conversation_id)).fetchall()
        return [{"role": r["role"], "content": r["content"], "metadata": json.loads(r["metadata"] or "{}"),
                 "timestamp": r["timestamp"]} for r in rows]

    def delete_conversation(self, user_id: str, conversation_id: str) -> bool:
        with self.lock:
            cur = self.conn.execute("DELETE FROM conversations WHERE user_id=? AND conversation_id=?",
                                    (user_id, conversation_id))
            self.conn.execute("DELETE FROM messages WHERE user_id=? AND conversation_id=?",
                              (user_id, conversation_id))
            self.conn.commit()
        return cur.rowcount > 0

    def analytics(self, user_id: str) -> Dict[str, Any]:
        with self.lock:
            convs = self.conn.execute("SELECT COUNT(*) FROM conversations WHERE user_id=?", (user_id,)).fetchone()[0]
            rows = self.conn.execute("SELECT metadata FROM messages WHERE user_id=? AND role='assistant'",
                                     (user_id,)).fetchall()
        return _summarize(convs, [json.loads(r[0] or "{}") for r in rows])


class MongoConversationStore:
    backend = "mongodb"

    def __init__(self, uri: str):
        from pymongo import ASCENDING, DESCENDING, MongoClient
        self.client = MongoClient(uri, serverSelectionTimeoutMS=3000)
        self.client.admin.command("ping")
        self.db = self.client[MONGO_DB]
        self.db.conversations.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
        self.db.conversations.create_index("conversation_id", unique=True)
        self.db.messages.create_index([("conversation_id", ASCENDING), ("timestamp", ASCENDING)])

    def create_conversation(self, user_id: str, title: Optional[str] = None,
                            conversation_id: Optional[str] = None) -> Dict[str, Any]:
        conv = {"conversation_id": conversation_id or new_conversation_id(), "user_id": user_id,
                "title": title or "New chat", "created_at": _now(), "updated_at": _now(), "message_count": 0}
        self.db.conversations.insert_one(dict(conv))
        return conv

    def list_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        return list(self.db.conversations.find({"user_id": user_id}, {"_id": 0})
                    .sort("updated_at", -1).limit(limit))

    def add_message(self, user_id: str, conversation_id: str, role: str, content: str,
                    metadata: Optional[Dict] = None) -> None:
        self.db.messages.insert_one({"conversation_id": conversation_id, "user_id": user_id, "role": role,
                                     "content": content, "metadata": metadata or {}, "timestamp": _now()})
        update: Dict[str, Any] = {"$set": {"updated_at": _now()}, "$inc": {"message_count": 1}}
        self.db.conversations.update_one({"conversation_id": conversation_id, "user_id": user_id}, update)
        if role == "user":
            self.db.conversations.update_one({"conversation_id": conversation_id, "title": "New chat"},
                                             {"$set": {"title": _title_from(content)}})

    def get_messages(self, user_id: str, conversation_id: str) -> List[Dict[str, Any]]:
        return list(self.db.messages.find({"user_id": user_id, "conversation_id": conversation_id},
                                          {"_id": 0, "role": 1, "content": 1, "metadata": 1, "timestamp": 1})
                    .sort("timestamp", 1))

    def delete_conversation(self, user_id: str, conversation_id: str) -> bool:
        res = self.db.conversations.delete_one({"user_id": user_id, "conversation_id": conversation_id})
        self.db.messages.delete_many({"user_id": user_id, "conversation_id": conversation_id})
        return res.deleted_count > 0

    def analytics(self, user_id: str) -> Dict[str, Any]:
        convs = self.db.conversations.count_documents({"user_id": user_id})
        metas = [m.get("metadata", {}) for m in self.db.messages.find({"user_id": user_id, "role": "assistant"},
                                                                      {"metadata": 1})]
        return _summarize(convs, metas)


def _summarize(conversations: int, metas: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_route: Dict[str, int] = {}
    by_mode: Dict[str, int] = {}
    for m in metas:
        by_route[m.get("route") or "unknown"] = by_route.get(m.get("route") or "unknown", 0) + 1
        by_mode[m.get("mode") or "standard"] = by_mode.get(m.get("mode") or "standard", 0) + 1
    return {"conversations": conversations, "questions_answered": len(metas),
            "answers_by_route": by_route, "answers_by_mode": by_mode}


def _make_store():
    if MONGO_URI:
        try:
            store = MongoConversationStore(MONGO_URI)
            logger.info("Conversation history: MongoDB")
            return store
        except Exception as e:
            logger.warning("MongoDB unavailable (%s) — using local SQLite for chat history.", type(e).__name__)
    return SQLiteConversationStore()


conversation_manager = _make_store()
