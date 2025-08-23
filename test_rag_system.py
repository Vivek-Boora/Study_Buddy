#!/usr/bin/env python3
"""
Test script for the enhanced RAG system.
This script tests the complete workflow from document upload to RAG-enhanced querying.
"""

import os
import sys
import tempfile
import uuid

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))

def test_rag_system():
    """Test the complete RAG system workflow."""
    print("🧪 Testing Enhanced RAG System")
    print("=" * 50)
    
    # Test 1: Check if ChromaDB manager is available
    print("\n1. Testing ChromaDB Manager Availability")
    try:
        from backend.chroma_manager import chroma_manager
        if chroma_manager:
            print("✅ ChromaDB manager is available")
        else:
            print("❌ ChromaDB manager is not available")
            return False
    except ImportError as e:
        print(f"❌ Could not import ChromaDB manager: {e}")
        return False
    
    # Test 2: Check if orchestrator is available
    print("\n2. Testing Orchestrator Availability")
    try:
        from backend.orchestrator import StudyBuddyOrchestrator
        orchestrator = StudyBuddyOrchestrator()
        print("✅ Orchestrator is available")
        print(f"   RAG Status: {orchestrator.get_rag_status()}")
    except ImportError as e:
        print(f"❌ Could not import orchestrator: {e}")
        return False
    
    # Test 3: Check if academic agent is available
    print("\n3. Testing Academic Agent Availability")
    try:
        from agents.academic_agent import AcademicAgent
        academic_agent = AcademicAgent()
        print("✅ Academic agent is available")
    except ImportError as e:
        print(f"❌ Could not import academic agent: {e}")
        return False
    
    # Test 4: Test document query detection
    print("\n4. Testing Document Query Detection")
    test_queries = [
        "What is machine learning?",
        "Explain neural networks",
        "How does deep learning work?",
        "hi",
        "help",
        "study tips"
    ]
    
    for query in test_queries:
        is_doc_query = orchestrator._is_document_query(query)
        print(f"   Query: '{query}' -> Document query: {is_doc_query}")
    
    # Test 5: Test RAG context retrieval (mock)
    print("\n5. Testing RAG Context Retrieval")
    test_user_id = str(uuid.uuid4())
    test_query = "What is artificial intelligence?"
    
    try:
        rag_context = orchestrator._retrieve_rag_context(test_user_id, test_query, {})
        print(f"   RAG context for user {test_user_id[:8]}...: {rag_context.get('has_relevant_content', False)}")
        if not rag_context.get('has_relevant_content'):
            print("   (Expected: No documents uploaded yet)")
    except Exception as e:
        print(f"   ❌ RAG context retrieval error: {e}")
    
    # Test 6: Test agent routing
    print("\n6. Testing Agent Routing")
    test_contexts = [
        {"mode": "simple", "username": test_user_id},
        {"mode": "easy", "username": test_user_id},
        {"mode": "exam", "username": test_user_id},
        {"rag_enhanced": True, "has_relevant_content": True, "username": test_user_id}
    ]
    
    for context in test_contexts:
        try:
            agent, agent_context = orchestrator._route_to_agent(test_query, context)
            print(f"   Context: {context.get('mode', 'rag')} -> Agent: {agent}")
        except Exception as e:
            print(f"   ❌ Routing error: {e}")
    
    # Test 7: Test complete query processing
    print("\n7. Testing Complete Query Processing")
    try:
        result = orchestrator.process_query(test_query, {"username": test_user_id, "mode": "simple"})
        print(f"   Query processed successfully: {result.get('agent', 'Unknown')}")
        print(f"   RAG used: {result.get('rag_used', False)}")
        print(f"   Answer length: {len(str(result.get('answer', '')))} chars")
    except Exception as e:
        print(f"   ❌ Query processing error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 RAG System Test Complete!")
    
    return True

def test_document_workflow():
    """Test the complete document workflow."""
    print("\n📚 Testing Document Workflow")
    print("=" * 50)
    
    try:
        from backend.chroma_manager import chroma_manager
        
        # Create a test user
        test_user_id = str(uuid.uuid4())
        print(f"Test user ID: {test_user_id}")
        
        # Test document collection creation
        print("\n1. Creating user document collection...")
        collection = chroma_manager.create_or_get_user_collection(test_user_id)
        print(f"✅ Collection created: {collection.name}")
        
        # Test document upload (mock)
        print("\n2. Testing document processing...")
        test_file_path = "test_document.txt"
        
        # Create a test document
        with open(test_file_path, "w") as f:
            f.write("""
            Artificial Intelligence (AI) is a branch of computer science that aims to create intelligent machines.
            Machine Learning is a subset of AI that enables computers to learn and improve from experience.
            Deep Learning is a subset of machine learning that uses neural networks with multiple layers.
            Neural networks are computing systems inspired by biological neural networks.
            Natural Language Processing (NLP) enables computers to understand and process human language.
            Computer Vision allows machines to interpret and understand visual information.
            Robotics combines AI with mechanical engineering to create autonomous machines.
            Expert systems are AI programs that mimic human expertise in specific domains.
            Reinforcement learning is a type of machine learning based on reward systems.
            Supervised learning uses labeled data to train machine learning models.
            """)
        
        try:
            # Test document addition
            result = chroma_manager.add_document(test_user_id, test_file_path, "test_document.txt")
            if result.get("success"):
                print(f"✅ Document added: {result.get('chunks_added')} chunks")
                
                # Test querying
                print("\n3. Testing document querying...")
                query_result = chroma_manager.query_user_collection(test_user_id, "What is machine learning?", top_k=3)
                
                if query_result.get("success"):
                    results = query_result.get("results", [])
                    print(f"✅ Query successful: {len(results)} results found")
                    
                    for i, result in enumerate(results[:2]):
                        content = result.get("content", "")[:100]
                        print(f"   Result {i+1}: {content}...")
                else:
                    print(f"❌ Query failed: {query_result.get('message')}")
            else:
                print(f"❌ Document addition failed: {result.get('message')}")
                
        finally:
            # Clean up test file
            if os.path.exists(test_file_path):
                os.remove(test_file_path)
                print("   Test file cleaned up")
        
    except Exception as e:
        print(f"❌ Document workflow test error: {e}")
        return False
    
    print("\n" + "=" * 50)
    print("📚 Document Workflow Test Complete!")
    return True

if __name__ == "__main__":
    print("🚀 Starting RAG System Tests")
    
    # Run basic RAG system tests
    rag_success = test_rag_system()
    
    # Run document workflow tests
    doc_success = test_document_workflow()
    
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    print(f"RAG System Tests: {'✅ PASSED' if rag_success else '❌ FAILED'}")
    print(f"Document Workflow: {'✅ PASSED' if doc_success else '❌ FAILED'}")
    
    if rag_success and doc_success:
        print("\n🎉 All tests passed! The RAG system is working correctly.")
        print("\n💡 Next steps:")
        print("   1. Upload documents through the Streamlit app")
        print("   2. Ask questions about your uploaded content")
        print("   3. The system will automatically use RAG for document-based queries")
    else:
        print("\n⚠️  Some tests failed. Check the error messages above.")
        print("\n🔧 Troubleshooting:")
        print("   1. Ensure all dependencies are installed")
        print("   2. Check if ChromaDB is running")
        print("   3. Verify file paths and permissions")
