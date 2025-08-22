import os
import uuid
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
import logging
from pymongo import MongoClient
from pymongo.errors import PyMongoError
from bson import ObjectId

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ConversationManager:
    """
    Manages conversation history storage in MongoDB for multi-user RAG system.
    Each user gets their own conversation collection with UUID-based isolation.
    """
    
    def __init__(self, mongo_uri: str = None, database_name: str = "study_buddy"):
        """
        Initialize MongoDB connection.
        
        Args:
            mongo_uri: MongoDB connection string (defaults to localhost)
            database_name: Database name for the application
        """
        self.mongo_uri = mongo_uri or os.getenv("MONGO_URI", "mongodb://localhost:27017/")
        self.database_name = database_name
        
        try:
            # Connect to MongoDB
            self.client = MongoClient(self.mongo_uri)
            self.db = self.client[database_name]
            
            # Test connection
            self.client.admin.command('ping')
            logger.info(f"Successfully connected to MongoDB: {self.database_name}")
            
            # Create indexes for better performance
            self._create_indexes()
            
        except PyMongoError as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    def _create_indexes(self):
        """Create database indexes for optimal performance."""
        try:
            # Users collection indexes
            self.db.users.create_index("user_id", unique=True)
            self.db.users.create_index("created_at")
            
            # Conversations collection indexes
            self.db.conversations.create_index([("user_id", 1), ("created_at", -1)])
            self.db.conversations.create_index([("user_id", 1), ("session_id", 1)])
            self.db.conversations.create_index("conversation_id", unique=True)
            
            # Messages collection indexes
            self.db.messages.create_index([("conversation_id", 1), ("timestamp", 1)])
            self.db.messages.create_index([("user_id", 1), ("timestamp", -1)])
            
            # Document queries collection indexes
            self.db.document_queries.create_index([("user_id", 1), ("timestamp", -1)])
            self.db.document_queries.create_index("query_id", unique=True)
            
            logger.info("Database indexes created successfully")
            
        except PyMongoError as e:
            logger.error(f"Failed to create indexes: {e}")
    
    def create_user(self, user_id: str, username: str = None) -> Dict[str, Any]:
        """
        Create a new user in the system.
        
        Args:
            user_id: Unique UUID for the user
            username: Optional username for the user
            
        Returns:
            Dictionary with user creation result
        """
        try:
            user_data = {
                "user_id": user_id,
                "username": username or f"user_{user_id[:8]}",
                "created_at": datetime.now(),
                "last_active": datetime.now(),
                "total_conversations": 0,
                "total_messages": 0,
                "total_queries": 0,
                "status": "active"
            }
            
            result = self.db.users.insert_one(user_data)
            
            if result.inserted_id:
                logger.info(f"User created successfully: {user_id}")
                return {
                    "success": True,
                    "user_id": user_id,
                    "username": user_data["username"],
                    "message": "User created successfully"
                }
            else:
                return {
                    "success": False,
                    "user_id": user_id,
                    "error": "Failed to create user",
                    "message": "User creation failed"
                }
                
        except PyMongoError as e:
            logger.error(f"Error creating user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def get_or_create_user(self, user_id: str, username: str = None) -> Dict[str, Any]:
        """
        Get existing user or create new one if doesn't exist.
        
        Args:
            user_id: Unique UUID for the user
            username: Optional username for the user
            
        Returns:
            Dictionary with user information
        """
        try:
            # Try to find existing user
            user = self.db.users.find_one({"user_id": user_id})
            
            if user:
                # Update last active timestamp
                self.db.users.update_one(
                    {"user_id": user_id},
                    {"$set": {"last_active": datetime.now()}}
                )
                
                return {
                    "success": True,
                    "user_id": user_id,
                    "username": user["username"],
                    "created_at": user["created_at"],
                    "total_conversations": user["total_conversations"],
                    "total_messages": user["total_messages"],
                    "total_queries": user["total_queries"],
                    "message": "User retrieved successfully"
                }
            else:
                # Create new user
                return self.create_user(user_id, username)
                
        except PyMongoError as e:
            logger.error(f"Error getting/creating user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def start_conversation(self, user_id: str, title: str = None, context: str = None) -> Dict[str, Any]:
        """
        Start a new conversation for a user.
        
        Args:
            user_id: Unique UUID for the user
            title: Optional conversation title
            context: Optional conversation context
            
        Returns:
            Dictionary with conversation creation result
        """
        try:
            # Ensure user exists
            user_result = self.get_or_create_user(user_id)
            if not user_result["success"]:
                return user_result
            
            conversation_id = str(uuid.uuid4())
            session_id = str(uuid.uuid4())
            
            conversation_data = {
                "conversation_id": conversation_id,
                "session_id": session_id,
                "user_id": user_id,
                "title": title or f"Conversation {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                "context": context,
                "created_at": datetime.now(),
                "last_updated": datetime.now(),
                "message_count": 0,
                "status": "active",
                "metadata": {
                    "user_agent": "Study Buddy RAG System",
                    "version": "1.0.0"
                }
            }
            
            result = self.db.conversations.insert_one(conversation_data)
            
            if result.inserted_id:
                # Update user's total conversations
                self.db.users.update_one(
                    {"user_id": user_id},
                    {"$inc": {"total_conversations": 1}}
                )
                
                logger.info(f"Conversation started for user {user_id}: {conversation_id}")
                return {
                    "success": True,
                    "conversation_id": conversation_id,
                    "session_id": session_id,
                    "user_id": user_id,
                    "title": conversation_data["title"],
                    "message": "Conversation started successfully"
                }
            else:
                return {
                    "success": False,
                    "user_id": user_id,
                    "error": "Failed to create conversation",
                    "message": "Conversation creation failed"
                }
                
        except PyMongoError as e:
            logger.error(f"Error starting conversation for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def add_message(self, conversation_id: str, user_id: str, message_type: str, 
                   content: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Add a message to a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
            message_type: Type of message (user, assistant, system)
            content: Message content
            metadata: Optional message metadata
            
        Returns:
            Dictionary with message addition result
        """
        try:
            # Verify conversation exists and belongs to user
            conversation = self.db.conversations.find_one({
                "conversation_id": conversation_id,
                "user_id": user_id
            })
            
            if not conversation:
                return {
                    "success": False,
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "error": "Conversation not found or access denied",
                    "message": "Invalid conversation ID"
                }
            
            message_data = {
                "message_id": str(uuid.uuid4()),
                "conversation_id": conversation_id,
                "user_id": user_id,
                "message_type": message_type,  # user, assistant, system
                "content": content,
                "timestamp": datetime.now(),
                "metadata": metadata or {}
            }
            
            result = self.db.messages.insert_one(message_data)
            
            if result.inserted_id:
                # Update conversation message count and last updated
                self.db.conversations.update_one(
                    {"conversation_id": conversation_id},
                    {
                        "$inc": {"message_count": 1},
                        "$set": {"last_updated": datetime.now()}
                    }
                )
                
                # Update user's total messages
                self.db.users.update_one(
                    {"user_id": user_id},
                    {"$inc": {"total_messages": 1}}
                )
                
                logger.info(f"Message added to conversation {conversation_id}")
                return {
                    "success": True,
                    "message_id": message_data["message_id"],
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "message_type": message_type,
                    "timestamp": message_data["timestamp"],
                    "message": "Message added successfully"
                }
            else:
                return {
                    "success": False,
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "error": "Failed to add message",
                    "message": "Message addition failed"
                }
                
        except PyMongoError as e:
            logger.error(f"Error adding message to conversation {conversation_id}: {e}")
            return {
                "success": False,
                "conversation_id": conversation_id,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def get_conversation_history(self, user_id: str, conversation_id: str = None, 
                                limit: int = 50) -> Dict[str, Any]:
        """
        Get conversation history for a user.
        
        Args:
            user_id: ID of the user
            conversation_id: Optional specific conversation ID
            limit: Maximum number of messages to return
            
        Returns:
            Dictionary with conversation history
        """
        try:
            if conversation_id:
                # Get specific conversation
                conversation = self.db.conversations.find_one({
                    "conversation_id": conversation_id,
                    "user_id": user_id
                })
                
                if not conversation:
                    return {
                        "success": False,
                        "user_id": user_id,
                        "conversation_id": conversation_id,
                        "error": "Conversation not found",
                        "message": "Invalid conversation ID"
                    }
                
                # Get messages for this conversation
                messages = list(self.db.messages.find({
                    "conversation_id": conversation_id
                }).sort("timestamp", 1).limit(limit))
                
                return {
                    "success": True,
                    "conversation": conversation,
                    "messages": messages,
                    "total_messages": len(messages),
                    "message": "Conversation history retrieved successfully"
                }
            else:
                # Get all conversations for user
                conversations = list(self.db.conversations.find({
                    "user_id": user_id
                }).sort("last_updated", -1).limit(limit))
                
                return {
                    "success": True,
                    "user_id": user_id,
                    "conversations": conversations,
                    "total_conversations": len(conversations),
                    "message": "User conversations retrieved successfully"
                }
                
        except PyMongoError as e:
            logger.error(f"Error getting conversation history for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def log_document_query(self, user_id: str, query: str, results: List[Dict], 
                          conversation_id: str = None) -> Dict[str, Any]:
        """
        Log a document query for analytics and history.
        
        Args:
            user_id: ID of the user
            query: Search query
            results: Query results
            conversation_id: Optional conversation ID
            
        Returns:
            Dictionary with logging result
        """
        try:
            query_id = str(uuid.uuid4())
            
            query_data = {
                "query_id": query_id,
                "user_id": user_id,
                "conversation_id": conversation_id,
                "query": query,
                "results_count": len(results),
                "timestamp": datetime.now(),
                "results_summary": {
                    "total_results": len(results),
                    "top_sources": [r.get("source_file", "Unknown") for r in results[:3]],
                    "avg_similarity": sum(r.get("similarity_score", 0) for r in results) / len(results) if results else 0
                }
            }
            
            result = self.db.document_queries.insert_one(query_data)
            
            if result.inserted_id:
                # Update user's total queries
                self.db.users.update_one(
                    {"user_id": user_id},
                    {"$inc": {"total_queries": 1}}
                )
                
                logger.info(f"Document query logged for user {user_id}")
                return {
                    "success": True,
                    "query_id": query_id,
                    "user_id": user_id,
                    "message": "Query logged successfully"
                }
            else:
                return {
                    "success": False,
                    "user_id": user_id,
                    "error": "Failed to log query",
                    "message": "Query logging failed"
                }
                
        except PyMongoError as e:
            logger.error(f"Error logging document query for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def get_user_analytics(self, user_id: str) -> Dict[str, Any]:
        """
        Get analytics for a specific user.
        
        Args:
            user_id: ID of the user
            
        Returns:
            Dictionary with user analytics
        """
        try:
            # Get user information
            user = self.db.users.find_one({"user_id": user_id})
            if not user:
                return {
                    "success": False,
                    "user_id": user_id,
                    "error": "User not found",
                    "message": "Invalid user ID"
                }
            
            # Get conversation statistics
            conversation_stats = self.db.conversations.aggregate([
                {"$match": {"user_id": user_id}},
                {"$group": {
                    "_id": None,
                    "total_conversations": {"$sum": 1},
                    "avg_messages_per_conversation": {"$avg": "$message_count"},
                    "longest_conversation": {"$max": "$message_count"}
                }}
            ]).next()
            
            # Get recent activity
            recent_messages = list(self.db.messages.find({
                "user_id": user_id
            }).sort("timestamp", -1).limit(10))
            
            # Get query statistics
            query_stats = self.db.document_queries.aggregate([
                {"$match": {"user_id": user_id}},
                {"$group": {
                    "_id": None,
                    "total_queries": {"$sum": 1},
                    "avg_results_per_query": {"$avg": "$results_count"},
                    "avg_similarity_score": {"$avg": "$results_summary.avg_similarity"}
                }}
            ]).next()
            
            analytics = {
                "user_id": user_id,
                "username": user["username"],
                "created_at": user["created_at"],
                "last_active": user["last_active"],
                "conversations": {
                    "total": conversation_stats["total_conversations"],
                    "avg_messages": round(conversation_stats["avg_messages_per_conversation"], 2),
                    "longest": conversation_stats["longest_conversation"]
                },
                "messages": {
                    "total": user["total_messages"],
                    "recent": recent_messages
                },
                "queries": {
                    "total": query_stats["total_queries"],
                    "avg_results": round(query_stats["avg_results_per_query"], 2),
                    "avg_similarity": round(query_stats["avg_similarity_score"], 3)
                }
            }
            
            return {
                "success": True,
                "analytics": analytics,
                "message": "User analytics retrieved successfully"
            }
            
        except PyMongoError as e:
            logger.error(f"Error getting analytics for user {user_id}: {e}")
            return {
                "success": False,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def close_conversation(self, conversation_id: str, user_id: str) -> Dict[str, Any]:
        """
        Close a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the user
            
        Returns:
            Dictionary with conversation closure result
        """
        try:
            result = self.db.conversations.update_one(
                {
                    "conversation_id": conversation_id,
                    "user_id": user_id
                },
                {
                    "$set": {
                        "status": "closed",
                        "closed_at": datetime.now(),
                        "last_updated": datetime.now()
                    }
                }
            )
            
            if result.modified_count > 0:
                logger.info(f"Conversation {conversation_id} closed for user {user_id}")
                return {
                    "success": True,
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "message": "Conversation closed successfully"
                }
            else:
                return {
                    "success": False,
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "error": "Conversation not found or already closed",
                    "message": "Failed to close conversation"
                }
                
        except PyMongoError as e:
            logger.error(f"Error closing conversation {conversation_id}: {e}")
            return {
                "success": False,
                "conversation_id": conversation_id,
                "user_id": user_id,
                "error": str(e),
                "message": f"Database error: {str(e)}"
            }
    
    def cleanup_old_conversations(self, days_old: int = 30) -> Dict[str, Any]:
        """
        Clean up old conversations and messages.
        
        Args:
            days_old: Number of days old to consider for cleanup
            
        Returns:
            Dictionary with cleanup result
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_old)
            
            # Find old conversations
            old_conversations = list(self.db.conversations.find({
                "last_updated": {"$lt": cutoff_date},
                "status": "closed"
            }))
            
            deleted_count = 0
            for conv in old_conversations:
                # Delete messages
                self.db.messages.delete_many({
                    "conversation_id": conv["conversation_id"]
                })
                
                # Delete conversation
                self.db.conversations.delete_one({
                    "conversation_id": conv["conversation_id"]
                })
                
                deleted_count += 1
            
            logger.info(f"Cleaned up {deleted_count} old conversations")
            return {
                "success": True,
                "deleted_conversations": deleted_count,
                "message": f"Cleanup completed: {deleted_count} conversations deleted"
            }
            
        except PyMongoError as e:
            logger.error(f"Error during cleanup: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Cleanup failed: {str(e)}"
            }

# Create a global instance
conversation_manager = ConversationManager()

# Export the main class and convenience functions
__all__ = [
    "ConversationManager",
    "conversation_manager"
]
