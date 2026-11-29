#!/usr/bin/env python3
"""
Test the complete RAG flow: Upload → Store → Query → Vector Search → AI Response
"""

import sys
import os
import time

# Add paths for imports
sys.path.append("backend")
sys.path.append(".")

def test_complete_flow():
    """Test the complete RAG pipeline."""
    
    print("🚀 Testing Complete RAG Pipeline")
    print("=" * 50)
    
    # Test 1: Initialize ChromaManager
    print("\n📚 Step 1: Initialize ChromaManager...")
    try:
        from backend.chroma_manager import ChromaManager
        chroma_manager = ChromaManager()
        
        if chroma_manager.client:
            print("✅ ChromaDB client initialized")
        else:
            print("❌ ChromaDB client failed")
            return False
            
        if chroma_manager.embedding_model:
            print("✅ Embedding model initialized")
        else:
            print("⚠️  Using fallback embeddings")
    except Exception as e:
        print(f"❌ ChromaManager initialization failed: {e}")
        return False
    
    # Test 2: Create a test document  
    print("\n📄 Step 2: Create test document...")
    test_user_id = "test_user_123"
    
    # Create a simple test file
    test_content = """
    Computer Networks
    
    What is a Computer Network?
    A computer network is a collection of interconnected devices that communicate with each other to share resources and exchange data.
    
    Network Topology:
    - Physical Topology: The physical arrangement of devices
    - Logical Topology: The way data flows between devices
    
    Network Types:
    - LAN (Local Area Network): A network that spans a small geographical area
    - WAN (Wide Area Network): A network that covers a large geographical area
    - MAN (Metropolitan Area Network): A network that connects multiple LANs
    
    Network Protocols:
    - TCP/IP: The most widely used protocol suite
    - HTTP: Used for web communication
    - FTP: Used for file transfer
    """
    
    # Write test file
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name
    
    print(f"✅ Test document created: {test_file_path}")
    
    # Test 3: Upload document to ChromaDB
    print("\n📤 Step 3: Upload document to ChromaDB...")
    try:
        result = chroma_manager.add_document(
            user_id=test_user_id,
            file_path=test_file_path,
            original_filename="computer_networks.txt",
            chunk_size=500,
            chunk_overlap=50
        )
        
        if result["success"]:
            print(f"✅ Document uploaded: {result['chunks_added']} chunks")
            print(f"📁 Collection: {result['collection_name']}")
        else:
            print(f"❌ Upload failed: {result['message']}")
            return False
    except Exception as e:
        print(f"❌ Upload failed: {e}")
        return False
    finally:
        # Clean up test file
        try:
            os.unlink(test_file_path)
        except:
            pass
    
    # Test 4: Query the document
    print("\n🔍 Step 4: Query the document...")
    test_query = "What are the different types of computer networks?"
    
    try:
        search_result = chroma_manager.query_user_collection(
            user_id=test_user_id,
            query=test_query,
            top_k=3
        )
        
        if search_result["success"]:
            results = search_result["results"]
            print(f"✅ Vector search found {len(results)} chunks")
            
            for i, chunk in enumerate(results[:2]):  # Show first 2 chunks
                print(f"  📝 Chunk {i+1}: {chunk['content'][:100]}...")
                print(f"     📊 Similarity: {chunk['similarity_score']:.3f}")
        else:
            print(f"❌ Query failed: {search_result['message']}")
            return False
    except Exception as e:
        print(f"❌ Query failed: {e}")
        return False
    
    # Test 5: Test orchestrator
    print("\n🎯 Step 5: Test orchestrator...")
    try:
        from backend.orchestrator import StudyBuddyOrchestrator
        orchestrator = StudyBuddyOrchestrator()
        
        context = {
            "mode": "exam",
            "username": test_user_id,
            "user_id": test_user_id,
            "query": test_query
        }
        
        ai_result = orchestrator.process_study_query(test_query, context)
        
        if ai_result and ai_result.get("answer"):
            print("✅ Orchestrator returned answer")
            print(f"🤖 Agent: {ai_result.get('agent', 'Unknown')}")
            print(f"📚 RAG used: {ai_result.get('rag_used', False)}")
            print(f"📝 Answer preview: {ai_result['answer'][:200]}...")
            
            if ai_result.get('rag_used'):
                print("🎉 RAG pipeline working correctly!")
            else:
                print("⚠️  RAG not used - check document matching")
        else:
            print("❌ Orchestrator failed to return answer")
            return False
    except Exception as e:
        print(f"❌ Orchestrator test failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("\n" + "=" * 50)
    print("🎉 Complete RAG pipeline test successful!")
    print("✅ Upload → Store → Query → Vector Search → AI Response")
    return True

if __name__ == "__main__":
    success = test_complete_flow()
    
    if success:
        print("\n💡 Your RAG pipeline is working! You can now:")
        print("   1. Upload documents in the frontend")
        print("   2. Ask questions about your documents")
        print("   3. Get AI answers based on your content")
    else:
        print("\n❌ RAG pipeline has issues. Check the errors above.")
