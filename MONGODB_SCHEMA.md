# 🗄️ MongoDB Schema for Study Buddy RAG System

## 🎯 **Overview**

This document defines the MongoDB schema for the Study Buddy RAG system, which stores conversation history, user analytics, and document query logs. The system uses UUID-based user identification for complete data isolation.

## 🏗️ **Database Structure**

```
Database: study_buddy
├── Collection: users
├── Collection: conversations
├── Collection: messages
└── Collection: document_queries
```

## 👤 **Users Collection**

Stores user information and statistics.

### **Schema**
```json
{
  "_id": "ObjectId",
  "user_id": "String (UUID) - Unique identifier",
  "username": "String - Display name",
  "created_at": "Date - User creation timestamp",
  "last_active": "Date - Last activity timestamp",
  "total_conversations": "Number - Total conversations created",
  "total_messages": "Number - Total messages sent",
  "total_queries": "Number - Total document queries",
  "status": "String - User status (active, inactive, banned)"
}
```

### **Indexes**
```javascript
db.users.createIndex("user_id", { unique: true })
db.users.createIndex("created_at")
```

### **Example Document**
```json
{
  "_id": ObjectId("507f1f77bcf86cd799439011"),
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "username": "user_550e8400",
  "created_at": ISODate("2024-12-23T14:30:22.123Z"),
  "last_active": ISODate("2024-12-23T15:45:33.456Z"),
  "total_conversations": 5,
  "total_messages": 23,
  "total_queries": 12,
  "status": "active"
}
```

## 💬 **Conversations Collection**

Stores conversation metadata and session information.

### **Schema**
```json
{
  "_id": "ObjectId",
  "conversation_id": "String (UUID) - Unique conversation identifier",
  "session_id": "String (UUID) - Session identifier",
  "user_id": "String (UUID) - User who owns the conversation",
  "title": "String - Conversation title",
  "context": "String - Optional conversation context",
  "created_at": "Date - Conversation creation timestamp",
  "last_updated": "Date - Last message timestamp",
  "message_count": "Number - Total messages in conversation",
  "status": "String - Conversation status (active, closed)",
  "closed_at": "Date - Optional closing timestamp",
  "metadata": {
    "user_agent": "String - Client user agent",
    "version": "String - System version"
  }
}
```

### **Indexes**
```javascript
db.conversations.createIndex([("user_id", 1), ("created_at", -1)])
db.conversations.createIndex([("user_id", 1), ("session_id", 1)])
db.conversations.createIndex("conversation_id", { unique: true })
```

### **Example Document**
```json
{
  "_id": ObjectId("507f1f77bcf86cd799439012"),
  "conversation_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
  "session_id": "6ba7b811-9dad-11d1-80b4-00c04fd430c8",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Machine Learning Discussion",
  "context": "Discussion about ML algorithms and applications",
  "created_at": ISODate("2024-12-23T14:30:22.123Z"),
  "last_updated": ISODate("2024-12-23T15:45:33.456Z"),
  "message_count": 8,
  "status": "active",
  "metadata": {
    "user_agent": "Study Buddy RAG System",
    "version": "1.0.0"
  }
}
```

## 💭 **Messages Collection**

Stores individual messages within conversations.

### **Schema**
```json
{
  "_id": "ObjectId",
  "message_id": "String (UUID) - Unique message identifier",
  "conversation_id": "String (UUID) - Conversation this message belongs to",
  "user_id": "String (UUID) - User who sent the message",
  "message_type": "String - Message type (user, assistant, system)",
  "content": "String - Message content",
  "timestamp": "Date - Message timestamp",
  "metadata": {
    "source": "String - Message source",
    "model": "String - AI model used (if applicable)",
    "tokens": "Number - Token count (if applicable)"
  }
}
```

### **Indexes**
```javascript
db.messages.createIndex([("conversation_id", 1), ("timestamp", 1)])
db.messages.createIndex([("user_id", 1), ("timestamp", -1)])
```

### **Example Document**
```json
{
  "_id": ObjectId("507f1f77bcf86cd799439013"),
  "message_id": "6ba7b812-9dad-11d1-80b4-00c04fd430c8",
  "conversation_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "message_type": "user",
  "content": "What is machine learning?",
  "timestamp": ISODate("2024-12-23T14:30:22.123Z"),
  "metadata": {
    "source": "web_interface",
    "model": null,
    "tokens": 6
  }
}
```

## 🔍 **Document Queries Collection**

Stores document search queries and results for analytics.

### **Schema**
```json
{
  "_id": "ObjectId",
  "query_id": "String (UUID) - Unique query identifier",
  "user_id": "String (UUID) - User who made the query",
  "conversation_id": "String (UUID) - Optional conversation context",
  "query": "String - Search query text",
  "results_count": "Number - Number of results returned",
  "timestamp": "Date - Query timestamp",
  "results_summary": {
    "total_results": "Number - Total results found",
    "top_sources": ["String"] - Top document sources,
    "avg_similarity": "Number - Average similarity score"
  }
}
```

### **Indexes**
```javascript
db.document_queries.createIndex([("user_id", 1), ("timestamp", -1)])
db.document_queries.createIndex("query_id", { unique: true })
```

### **Example Document**
```json
{
  "_id": ObjectId("507f1f77bcf86cd799439014"),
  "query_id": "6ba7b813-9dad-11d1-80b4-00c04fd430c8",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "conversation_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
  "query": "machine learning algorithms",
  "results_count": 5,
  "timestamp": ISODate("2024-12-23T14:30:22.123Z"),
  "results_summary": {
    "total_results": 5,
    "top_sources": ["ml_basics.pdf", "algorithms.docx", "intro_ml.pdf"],
    "avg_similarity": 0.847
  }
}
```

## 🔐 **Data Isolation & Security**

### **User Isolation**
- **UUID-based Access Control**: Each user can only access their own data
- **Collection Filtering**: All queries include `user_id` filter
- **No Cross-User Access**: Impossible to access other users' conversations

### **Security Features**
- **Input Validation**: All inputs validated before database operations
- **SQL Injection Prevention**: MongoDB driver prevents injection attacks
- **Access Control**: User ID verified on every operation

## 📊 **Query Examples**

### **Get User Conversations**
```javascript
db.conversations.find(
  { "user_id": "550e8400-e29b-41d4-a716-446655440000" }
).sort({ "last_updated": -1 })
```

### **Get Conversation Messages**
```javascript
db.messages.find(
  { "conversation_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8" }
).sort({ "timestamp": 1 })
```

### **Get User Analytics**
```javascript
db.users.aggregate([
  { "$match": { "user_id": "550e8400-e29b-41d4-a716-446655440000" } },
  { "$lookup": {
    "from": "conversations",
    "localField": "user_id",
    "foreignField": "user_id",
    "as": "conversations"
  }},
  { "$lookup": {
    "from": "messages",
    "localField": "user_id",
    "foreignField": "user_id",
    "as": "messages"
  }}
])
```

### **Get Recent Activity**
```javascript
db.messages.find(
  { "user_id": "550e8400-e29b-41d4-a716-446655440000" }
).sort({ "timestamp": -1 }).limit(10)
```

## 🚀 **Performance Optimization**

### **Indexing Strategy**
- **Compound Indexes**: Optimized for common query patterns
- **Unique Constraints**: Ensures data integrity
- **Timestamp Indexes**: Fast chronological queries

### **Query Optimization**
- **Projection**: Only fetch required fields
- **Limit**: Use pagination for large result sets
- **Aggregation**: Use MongoDB aggregation for complex analytics

## 🔄 **Data Lifecycle**

### **Data Retention**
- **Active Conversations**: Kept indefinitely
- **Closed Conversations**: Configurable retention period
- **Query Logs**: Kept for analytics (configurable)

### **Cleanup Operations**
```javascript
// Clean up old closed conversations
db.conversations.deleteMany({
  "status": "closed",
  "last_updated": { "$lt": new Date(Date.now() - 30*24*60*60*1000) }
})

// Clean up old messages
db.messages.deleteMany({
  "timestamp": { "$lt": new Date(Date.now() - 30*24*60*60*1000) }
})
```

## 📈 **Scalability Considerations**

### **Horizontal Scaling**
- **Sharding**: Can be sharded by `user_id` for large deployments
- **Replica Sets**: Read replicas for analytics queries
- **Connection Pooling**: Efficient connection management

### **Performance Monitoring**
- **Query Performance**: Monitor slow queries
- **Index Usage**: Track index effectiveness
- **Storage Growth**: Monitor collection sizes

## 🛠️ **Maintenance Operations**

### **Regular Tasks**
```javascript
// Update user statistics
db.users.updateMany(
  {},
  { "$set": { "last_active": new Date() } }
)

// Clean up old data
db.document_queries.deleteMany({
  "timestamp": { "$lt": new Date(Date.now() - 90*24*60*60*1000) }
})
```

### **Backup Strategy**
- **Point-in-time Recovery**: Regular backups
- **Incremental Backups**: Efficient backup process
- **Cross-region Replication**: Disaster recovery

## 🎯 **Use Cases**

### **Perfect For**
- **Multi-tenant SaaS applications**
- **Educational platforms**
- **Customer support systems**
- **Research collaboration tools**
- **Any application requiring user conversation history**

### **Benefits**
- **Complete Data Isolation**: No cross-user data leakage
- **Rich Analytics**: Comprehensive user activity tracking
- **Scalable Architecture**: Ready for enterprise deployment
- **Real-time Updates**: Live conversation tracking

## 🏆 **Summary**

This MongoDB schema provides:

✅ **Complete user isolation** with UUID-based access control  
✅ **Rich conversation history** with message threading  
✅ **Comprehensive analytics** for user behavior tracking  
✅ **Scalable architecture** ready for enterprise deployment  
✅ **Performance optimization** with strategic indexing  
✅ **Data security** with input validation and access control  

Perfect for building secure, multi-tenant RAG applications with rich conversation history! 🚀
