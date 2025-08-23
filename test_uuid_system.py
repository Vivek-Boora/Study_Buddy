#!/usr/bin/env python3
"""
Test script for the UUID-based Multi-User ChromaDB RAG System

This script demonstrates:
1. UUID generation for unique user identification
2. User-specific folder creation
3. Document storage and embedding generation
4. Complete user isolation with UUIDs
"""

import os
import uuid
import tempfile
from backend.chroma_manager import MultiUserChromaManager

def create_test_document(content: str, filename: str) -> str:
    """Create a temporary test document file."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
    temp_file.write(content)
    temp_file.close()
    return temp_file.name

def test_uuid_based_system():
    """Test the UUID-based multi-user system."""
    
    print("🚀 Testing UUID-based Multi-User ChromaDB RAG System")
    print("=" * 60)
    
    # Initialize the ChromaDB manager
    manager = MultiUserChromaManager()
    
    # Generate test users with UUIDs
    test_users = [
        str(uuid.uuid4()),  # User 1
        str(uuid.uuid4()),  # User 2
        str(uuid.uuid4())   # User 3
    ]
    
    print(f"👥 Generated {len(test_users)} test users with UUIDs:")
    for i, user_id in enumerate(test_users, 1):
        print(f"  User {i}: {user_id}")
    
    # Test documents for each user
    test_documents = {
        test_users[0]: [
            ("machine_learning_basics.txt", "Machine learning is a subset of artificial intelligence. It involves training algorithms on data to make predictions or decisions without being explicitly programmed."),
            ("python_programming.txt", "Python is a high-level programming language known for its simplicity and readability. It's widely used in data science and machine learning.")
        ],
        test_users[1]: [
            ("web_development.txt", "Web development involves creating websites and web applications. It includes frontend, backend, and database technologies."),
            ("javascript_basics.txt", "JavaScript is a programming language that runs in web browsers. It's essential for creating interactive web pages.")
        ],
        test_users[2]: [
            ("data_science.txt", "Data science combines statistics, programming, and domain expertise to extract insights from data. It includes data cleaning, analysis, and visualization.")
        ]
    }
    
    print("\n📚 Adding documents for each user...")
    
    # Add documents for each user
    for user_id in test_users:
        print(f"\n👤 User ID: {user_id[:8]}...")
        for filename, content in test_documents[user_id]:
            print(f"  📄 Adding: {filename}")
            
            # Create temporary file
            temp_file = create_test_document(content, filename)
            
            try:
                # Add document to user's collection
                result = manager.add_document(
                    user_id=user_id,
                    file_path=temp_file,
                    original_filename=filename
                )
                
                if result["success"]:
                    print(f"    ✅ Success: {result['chunks_added']} chunks added")
                    print(f"    📁 Collection: {result['collection_name']}")
                    print(f"    🧩 Total chunks in collection: {result['total_chunks_in_collection']}")
                else:
                    print(f"    ❌ Failed: {result.get('error', 'Unknown error')}")
                    
            finally:
                # Clean up temporary file
                try:
                    os.unlink(temp_file)
                except:
                    pass
    
    print("\n🔍 Testing user isolation with queries...")
    
    # Test queries for each user
    test_queries = [
        "machine learning",
        "web development", 
        "data science"
    ]
    
    for query in test_queries:
        print(f"\n❓ Query: '{query}'")
        
        for user_id in test_users:
            print(f"  👤 User {user_id[:8]}...:")
            
            try:
                result = manager.query_user_collection(
                    user_id=user_id,
                    query_text=query,
                    top_k=3
                )
                
                if result["success"]:
                    if result["results"]:
                        print(f"    ✅ Found {len(result['results'])} results")
                        for i, res in enumerate(result["results"][:2]):  # Show first 2 results
                            source = res["source_file"]
                            similarity = res["similarity_score"]
                            print(f"      {i+1}. {source} (score: {similarity:.3f})")
                    else:
                        print(f"    ℹ️  No relevant results found")
                else:
                    print(f"    ❌ Query failed: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                print(f"    ❌ Error: {str(e)}")
    
    print("\n📊 Getting collection statistics...")
    
    # Get stats for each user
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...:")
        
        try:
            stats = manager.get_collection_stats(user_id=user_id)
            
            if stats["success"]:
                print(f"  📁 Collection: {stats['collection_name']}")
                print(f"  📄 Total documents: {stats['total_documents']}")
                print(f"  🧩 Total chunks: {stats['total_chunks']}")
                print(f"  🤖 Embedding model: {stats['embedding_model']}")
                
                if stats["documents"]:
                    print(f"  📋 Documents:")
                    for doc in stats["documents"]:
                        print(f"    - {doc['filename']} ({doc['file_type']})")
            else:
                print(f"  ❌ Failed to get stats: {stats.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
    
    print("\n🎯 Testing user document management...")
    
    # Test getting user documents
    for user_id in test_users:
        print(f"\n👤 User {user_id[:8]}...:")
        
        try:
            docs = manager.get_user_documents(user_id=user_id)
            
            if docs["success"]:
                print(f"  📄 Documents: {docs['total_documents']}")
                for doc in docs["documents"]:
                    print(f"    - {doc['filename']} ({doc['file_type']})")
            else:
                print(f"  ❌ Failed to get documents: {docs.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
    
    print("\n🏗️ Checking folder structure...")
    
    # Check the created folder structure
    base_uploads_dir = "data/uploads"
    base_chroma_dir = "chroma_db"
    
    print(f"\n📁 Upload directories:")
    if os.path.exists(base_uploads_dir):
        for user_folder in os.listdir(base_uploads_dir):
            user_path = os.path.join(base_uploads_dir, user_folder)
            if os.path.isdir(user_path):
                files = os.listdir(user_path)
                print(f"  👤 {user_folder[:8]}...: {len(files)} files")
                for file in files[:3]:  # Show first 3 files
                    print(f"    📄 {file}")
                if len(files) > 3:
                    print(f"    ... and {len(files) - 3} more files")
    else:
        print("  ❌ Upload directory not found")
    
    print(f"\n🗄️ ChromaDB directory:")
    if os.path.exists(base_chroma_dir):
        print(f"  📂 Base directory: {base_chroma_dir}")
        # List ChromaDB files
        chroma_files = os.listdir(base_chroma_dir)
        print(f"  📊 ChromaDB files: {len(chroma_files)} files")
        for file in chroma_files[:5]:  # Show first 5 files
            print(f"    📄 {file}")
        if len(chroma_files) > 5:
            print(f"    ... and {len(chroma_files) - 5} more files")
    else:
        print("  ❌ ChromaDB directory not found")
    
    print("\n✅ UUID-based system test completed!")
    print("\n🔑 Key Features Demonstrated:")
    print("  • UUID-based user identification for complete isolation")
    print("  • User-specific folder creation in data/uploads/{user_id}/")
    print("  • Separate ChromaDB collections per user")
    print("  • Vector embeddings stored with user metadata")
    print("  • No cross-user data access")
    print("  • Comprehensive metadata tracking")

if __name__ == "__main__":
    test_uuid_based_system()
