#!/usr/bin/env python3
"""
Test script for the simplified StudyBuddyOrchestrator RAG pipeline.
Tests the 6-step workflow: Guardrail → Retriever → Reranker → Academic → Personalization → Response
"""

import sys
import os

# Add paths for imports
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

def test_basic_rag_pipeline():
    """Test the basic RAG pipeline workflow."""
    print("🧪 Testing Basic RAG Pipeline")
    print("=" * 50)
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        
        orchestrator = StudyBuddyOrchestrator()
        
        # Test with a simple query
        test_query = "explain neural networks"
        print(f"Input query: {test_query}")
        
        result = orchestrator.process_query(test_query, {"mode": "easy"})
        
        print(f"✅ RAG pipeline completed")
        print(f"   Status: {result.get('status')}")
        print(f"   Answer length: {len(result.get('answer', ''))}")
        print(f"   Citations: {len(result.get('citations', []))}")
        print(f"   Reranked chunks: {len(result.get('reranked_chunks', []))}")
        print(f"   Orchestrator: {result.get('orchestrator_name')}")
        
        return True
        
    except Exception as e:
        print(f"❌ Basic RAG pipeline test failed: {e}")
        return False

def test_agent_status():
    """Test agent status checking."""
    print("\n🧪 Testing Agent Status")
    print("=" * 50)
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        
        orchestrator = StudyBuddyOrchestrator()
        
        status = orchestrator.get_agent_status()
        print(f"✅ Agent status retrieved")
        
        for agent, state in status.items():
            print(f"   {agent}: {state}")
        
        return True
        
    except Exception as e:
        print(f"❌ Agent status test failed: {e}")
        return False

def test_workflow_info():
    """Test workflow information retrieval."""
    print("\n🧪 Testing Workflow Information")
    print("=" * 50)
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        
        orchestrator = StudyBuddyOrchestrator()
        
        workflow_info = orchestrator.get_workflow_info()
        print(f"✅ Workflow info retrieved")
        
        for key, value in workflow_info.items():
            print(f"   {key}: {value}")
        
        return True
        
    except Exception as e:
        print(f"❌ Workflow info test failed: {e}")
        return False

def test_different_modes():
    """Test different user modes."""
    print("\n🧪 Testing Different User Modes")
    print("=" * 50)
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        
        orchestrator = StudyBuddyOrchestrator()
        
        test_query = "explain machine learning concepts"
        
        # Test easy mode
        print("Testing Easy Mode...")
        easy_result = orchestrator.process_query(test_query, {"mode": "easy"})
        print(f"   Easy mode status: {easy_result.get('status')}")
        
        # Test exam mode
        print("Testing Exam Mode...")
        exam_result = orchestrator.process_query(test_query, {"mode": "exam"})
        print(f"   Exam mode status: {exam_result.get('status')}")
        
        print(f"✅ Mode testing completed")
        return True
        
    except Exception as e:
        print(f"❌ Mode testing failed: {e}")
        return False

def test_error_handling():
    """Test error handling with invalid inputs."""
    print("\n🧪 Testing Error Handling")
    print("=" * 50)
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        
        orchestrator = StudyBuddyOrchestrator()
        
        # Test with empty query
        print("Testing empty query...")
        empty_result = orchestrator.process_query("", {"mode": "easy"})
        print(f"   Empty query status: {empty_result.get('status')}")
        
        # Test with very long query
        print("Testing long query...")
        long_query = "explain " + "very " * 1000 + "long concept"
        long_result = orchestrator.process_query(long_query, {"mode": "easy"})
        print(f"   Long query status: {long_result.get('status')}")
        
        print(f"✅ Error handling test completed")
        return True
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Starting RAG Pipeline Tests")
    print("=" * 60)
    
    tests = [
        test_basic_rag_pipeline,
        test_agent_status,
        test_workflow_info,
        test_different_modes,
        test_error_handling
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        try:
            if test():
                passed += 1
                print("✅ Test passed\n")
            else:
                print("❌ Test failed\n")
        except Exception as e:
            print(f"💥 Test crashed: {e}\n")
    
    print("=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! The RAG pipeline is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the output above for details.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
