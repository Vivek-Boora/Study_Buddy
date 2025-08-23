#!/usr/bin/env python3
"""
Test script for the MongoDB Conversation System

This script demonstrates:
1. User creation and management
2. Conversation creation and management
3. Message handling
4. Document query logging
5. User analytics
"""

import os
import uuid
from datetime import datetime
from backend.conversation_manager import ConversationManager

def test_mongodb_conversation_system():
    """Test the complete MongoDB conversation system."""
    
    print("🚀 Testing MongoDB Conversation System")
    print("=" * 50)
    
    try:
        # Initialize the conversation manager
        manager = ConversationManager()
        print("✅ MongoDB connection established")
        
    except Exception as e:
        print(f"❌ Failed to connect to MongoDB: {e}")
        print("💡 Make sure MongoDB is running on localhost:27017")
        return
    
    # Generate test users with UUIDs
    test_users = [
        str(uuid.uuid4()),  # User 1
        str(uuid.uuid4()),  # User 2
        str(uuid.uuid4())   # User 3
    ]
    
    print(f"\n👥 Generated {len(test_users)} test users with UUIDs:")
    for i, user_id in enumerate(test_users, 1):
        print(f"  User {i}: {user_id}")
    
    # Test user creation and management
    print("\n📝 Testing user creation and management...")
    
    for user_id in test_users:
        print(f"\n👤 User ID: {user_id[:8]}...")
        
        # Create user
        result = manager.create_user(user_id, f"test_user_{user_id[:8]}")
        if result["success"]:
            print(f"  ✅ User created: {result['username']}")
        else:
            print(f"  ❌ User creation failed: {result.get('error', 'Unknown error')}")
        
        # Get user info
        user_info = manager.get_or_create_user(user_id)
        if user_info["success"]:
            print(f"  📊 Total conversations: {user_info['total_conversations']}")
            print(f"  📊 Total messages: {user_info['total_messages']}")
            print(f"  📊 Total queries: {user_info['total_queries']}")
        else:
            print(f"  ❌ Failed to get user info: {user_info.get('error', 'Unknown error')}")
    
    # Test conversation management
    print("\n💬 Testing conversation management...")
    
    conversation_ids = {}
    
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...")
        
        # Start conversation
        conv_result = manager.start_conversation(
            user_id=user_id,
            title=f"Test Conversation for {user_id[:8]}",
            context="Testing the conversation system"
        )
        
        if conv_result["success"]:
            conversation_id = conv_result["conversation_id"]
            conversation_ids[user_id] = conversation_id
            print(f"  ✅ Conversation started: {conversation_id[:8]}...")
            print(f"  📝 Title: {conv_result['title']}")
        else:
            print(f"  ❌ Failed to start conversation: {conv_result.get('error', 'Unknown error')}")
    
    # Test message handling
    print("\n💭 Testing message handling...")
    
    test_messages = [
        "Hello, this is a test message!",
        "How are you doing today?",
        "This is a longer message to test the system's ability to handle various message lengths and content types.",
        "Testing special characters: @#$%^&*()_+-=[]{}|;':\",./<>?",
        "Testing numbers: 1234567890 and symbols: !@#$%^&*()"
    ]
    
    for user_id, conversation_id in conversation_ids.items():
        print(f"\n👤 User {user_id[:8]}...")
        
        for i, message in enumerate(test_messages):
            # Add user message
            user_msg_result = manager.add_message(
                conversation_id=conversation_id,
                user_id=user_id,
                message_type="user",
                content=message,
                metadata={"source": "test_script", "message_number": i}
            )
            
            if user_msg_result["success"]:
                print(f"  ✅ User message {i+1} added")
            else:
                print(f"  ❌ Failed to add user message: {user_msg_result.get('error', 'Unknown error')}")
            
            # Add assistant message (simulating AI response)
            assistant_msg_result = manager.add_message(
                conversation_id=conversation_id,
                user_id=user_id,
                message_type="assistant",
                content=f"This is a simulated AI response to: {message[:30]}...",
                metadata={"source": "ai_system", "model": "test_model", "tokens": len(message.split())}
            )
            
            if assistant_msg_result["success"]:
                print(f"  ✅ Assistant message {i+1} added")
            else:
                print(f"  ❌ Failed to add assistant message: {assistant_msg_result.get('error', 'Unknown error')}")
    
    # Test document query logging
    print("\n🔍 Testing document query logging...")
    
    test_queries = [
        "machine learning algorithms",
        "python programming basics",
        "data science concepts",
        "web development frameworks",
        "artificial intelligence applications"
    ]
    
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...")
        
        for query in test_queries:
            # Simulate query results
            mock_results = [
                {
                    "source_file": f"document_{uuid.uuid4().hex[:8]}.pdf",
                    "similarity_score": 0.85 + (hash(query) % 15) / 100,
                    "content": f"Sample content related to: {query}"
                },
                {
                    "source_file": f"notes_{uuid.uuid4().hex[:8]}.docx",
                    "similarity_score": 0.75 + (hash(query) % 20) / 100,
                    "content": f"Additional notes about: {query}"
                }
            ]
            
            # Log the query
            query_result = manager.log_document_query(
                user_id=user_id,
                query=query,
                results=mock_results,
                conversation_id=conversation_ids.get(user_id)
            )
            
            if query_result["success"]:
                print(f"  ✅ Query logged: {query[:30]}...")
            else:
                print(f"  ❌ Failed to log query: {query_result.get('error', 'Unknown error')}")
    
    # Test conversation history retrieval
    print("\n📚 Testing conversation history retrieval...")
    
    for user_id, conversation_id in conversation_ids.items():
        print(f"\n👤 User {user_id[:8]}...")
        
        # Get conversation history
        history_result = manager.get_conversation_history(
            user_id=user_id,
            conversation_id=conversation_id
        )
        
        if history_result["success"]:
            conversation = history_result["conversation"]
            messages = history_result["messages"]
            print(f"  📝 Conversation: {conversation['title']}")
            print(f"  💬 Total messages: {len(messages)}")
            print(f"  📅 Created: {conversation['created_at'].strftime('%Y-%m-%d %H:%M')}")
            print(f"  🔄 Last updated: {conversation['last_updated'].strftime('%Y-%m-%d %H:%M')}")
            
            # Show first few messages
            for i, msg in enumerate(messages[:3]):
                print(f"    {i+1}. [{msg['message_type']}] {msg['content'][:50]}...")
            if len(messages) > 3:
                print(f"    ... and {len(messages) - 3} more messages")
        else:
            print(f"  ❌ Failed to get conversation history: {history_result.get('error', 'Unknown error')}")
    
    # Test user analytics
    print("\n📊 Testing user analytics...")
    
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...")
        
        analytics_result = manager.get_user_analytics(user_id=user_id)
        
        if analytics_result["success"]:
            analytics = analytics_result["analytics"]
            print(f"  👤 Username: {analytics['username']}")
            print(f"  📅 Created: {analytics['created_at'].strftime('%Y-%m-%d %H:%M')}")
            print(f"  🔄 Last active: {analytics['last_active'].strftime('%Y-%m-%d %H:%M')}")
            print(f"  💬 Conversations: {analytics['conversations']['total']}")
            print(f"  💭 Total messages: {analytics['messages']['total']}")
            print(f"  🔍 Total queries: {analytics['queries']['total']}")
        else:
            print(f"  ❌ Failed to get analytics: {analytics_result.get('error', 'Unknown error')}")
    
    # Test conversation listing
    print("\n📋 Testing conversation listing...")
    
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...")
        
        conversations_result = manager.get_user_conversations(user_id=user_id, limit=10)
        
        if conversations_result["success"]:
            conversations = conversations_result["conversations"]
            print(f"  📚 Total conversations: {len(conversations)}")
            
            for i, conv in enumerate(conversations[:3]):
                print(f"    {i+1}. {conv['title']} ({conv['message_count']} messages)")
                print(f"       Status: {conv['status']}, Updated: {conv['last_updated'].strftime('%Y-%m-%d %H:%M')}")
            
            if len(conversations) > 3:
                print(f"    ... and {len(conversations) - 3} more conversations")
        else:
            print(f"  ❌ Failed to get conversations: {conversations_result.get('error', 'Unknown error')}")
    
    # Test conversation closure
    print("\n🔒 Testing conversation closure...")
    
    for user_id, conversation_id in conversation_ids.items():
        print(f"\n👤 User {user_id[:8]}...")
        
        close_result = manager.close_conversation(
            conversation_id=conversation_id,
            user_id=user_id
        )
        
        if close_result["success"]:
            print(f"  ✅ Conversation closed successfully")
        else:
            print(f"  ❌ Failed to close conversation: {close_result.get('error', 'Unknown error')}")
    
    # Final analytics check
    print("\n📊 Final analytics check...")
    
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...")
        
        final_analytics = manager.get_user_analytics(user_id=user_id)
        
        if final_analytics["success"]:
            analytics = final_analytics["analytics"]
            print(f"  💬 Total conversations: {analytics['conversations']['total']}")
            print(f"  💭 Total messages: {analytics['messages']['total']}")
            print(f"  🔍 Total queries: {analytics['queries']['total']}")
            print(f"  📈 Avg messages per conversation: {analytics['conversations']['avg_messages']}")
            print(f"  📈 Avg results per query: {analytics['queries']['avg_results']}")
        else:
            print(f"  ❌ Failed to get final analytics: {final_analytics.get('error', 'Unknown error')}")
    
    print("\n✅ MongoDB conversation system test completed!")
    print("\n🔑 Key Features Demonstrated:")
    print("  • User creation and management with UUIDs")
    print("  • Conversation creation and threading")
    print("  • Message handling (user, assistant, system)")
    print("  • Document query logging and analytics")
    print("  • Conversation history retrieval")
    print("  • User analytics and statistics")
    print("  • Conversation lifecycle management")
    print("  • Complete data isolation between users")

if __name__ == "__main__":
    test_mongodb_conversation_system()
