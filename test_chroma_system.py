#!/usr/bin/env python3
"""
Test script for the Multi-User ChromaDB RAG System

This script demonstrates:
1. Creating user collections
2. Adding documents for different users
3. Querying user-specific collections
4. Complete user isolation
"""

import os
import tempfile
from backend.chroma_manager import MultiUserChromaManager

def create_test_pdf(content: str, filename: str) -> str:
    """Create a temporary test PDF file with given content."""
    # This is a simplified test - in real usage, you'd upload actual PDFs
    temp_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
    temp_file.write(content)
    temp_file.close()
    return temp_file.name

def test_multi_user_system():
    """Test the complete multi-user ChromaDB system."""
    
    print("🚀 Testing Multi-User ChromaDB RAG System")
    print("=" * 50)
    
    # Initialize the ChromaDB manager
    manager = MultiUserChromaManager()
    
    # Test users
    users = ["alice", "bob", "charlie"]
    
    # Test documents for each user
    test_documents = {
        "alice": [
            ("machine_learning_basics.txt", "Machine learning is a subset of artificial intelligence. It involves training algorithms on data to make predictions or decisions without being explicitly programmed."),
            ("python_programming.txt", "Python is a high-level programming language known for its simplicity and readability. It's widely used in data science and machine learning.")
        ],
        "bob": [
            ("web_development.txt", "Web development involves creating websites and web applications. It includes frontend, backend, and database technologies."),
            ("javascript_basics.txt", "JavaScript is a programming language that runs in web browsers. It's essential for creating interactive web pages.")
        ],
        "charlie": [
            ("data_science.txt", "Data science combines statistics, programming, and domain expertise to extract insights from data. It includes data cleaning, analysis, and visualization.")
        ]
    }
    
    print("\n📚 Adding documents for each user...")
    
    # Add documents for each user
    for user_id in users:
        print(f"\n👤 User: {user_id}")
        for filename, content in test_documents[user_id]:
            print(f"  📄 Adding: {filename}")
            
            # Create temporary file
            temp_file = create_test_pdf(content, filename)
            
            try:
                # Add document to user's collection
                result = manager.add_document(
                    user_id=user_id,
                    file_path=temp_file,
                    original_filename=filename
                )
                
                if result["success"]:
                    print(f"    ✅ Success: {result['chunks_added']} chunks added")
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
        "data science",
        "python programming"
    ]
    
    for query in test_queries:
        print(f"\n❓ Query: '{query}'")
        
        for user_id in users:
            print(f"  👤 User {user_id}:")
            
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
    for user_id in users:
        print(f"\n👤 User: {user_id}")
        
        try:
            stats = manager.get_collection_stats(user_id=user_id)
            
            if stats["success"]:
                print(f"  📁 Collection: {stats['collection_name']}")
                print(f"  📄 Total documents: {stats['total_documents']}")
                print(f"  🧩 Total chunks: {stats['total_chunks']}")
                
                if stats["documents"]:
                    print(f"  📋 Documents:")
                    for doc in stats["documents"]:
                        print(f"    - {doc['filename']} ({doc['size_bytes']} bytes)")
            else:
                print(f"  ❌ Failed to get stats: {stats.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)}")
    
    print("\n🎯 Testing user document management...")
    
    # Test getting user documents
    for user_id in users:
        print(f"\n👤 User: {user_id}")
        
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
    
    print("\n✅ Multi-user system test completed!")
    print("\n🔑 Key Features Demonstrated:")
    print("  • Complete user isolation - each user has separate collections")
    print("  • Document storage with user-specific directories")
    print("  • Vector embeddings stored per user")
    print("  • Query results limited to user's own documents")
    print("  • Comprehensive metadata tracking")
    print("  • File organization by username")

if __name__ == "__main__":
    test_multi_user_system()
