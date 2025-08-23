#!/usr/bin/env python3
"""
Test script for the AI Agent System
Demonstrates how any text input gets processed and refined by AI agents
"""

import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))

from backend.orchestrator import process_study_query

def test_ai_agent():
    """Test the AI agent system with various inputs."""
    
    print("🤖 Testing AI Agent System")
    print("=" * 50)
    
    # Test 1: Simple text query
    print("\n📝 Test 1: Simple Text Query")
    print("Input: 'What is machine learning?'")
    
    result = process_study_query(
        "What is machine learning?", 
        context={"mode": "easy"}
    )
    
    print(f"✅ Answer: {result.get('answer', 'No answer')}")
    print(f"🤖 Agent: {result.get('agent', 'Unknown')}")
    print(f"🔄 Routing: {result.get('routing_trace', 'Unknown')}")
    
    # Test 2: Complex query with mode
    print("\n📝 Test 2: Complex Query with Exam Mode")
    print("Input: 'Explain neural networks in detail for exam preparation'")
    
    result = process_study_query(
        "Explain neural networks in detail for exam preparation",
        context={"mode": "exam", "unit": "3"}
    )
    
    print(f"✅ Answer: {result.get('answer', 'No answer')}")
    print(f"🤖 Agent: {result.get('agent', 'Unknown')}")
    print(f"🎯 Mode: {result.get('context_used', {}).get('mode', 'Unknown')}")
    
    # Test 3: Syllabus-related query
    print("\n📝 Test 3: Syllabus-Related Query")
    print("Input: 'What are the course outcomes for unit 2?'")
    
    result = process_study_query(
        "What are the course outcomes for unit 2?",
        context={"mode": "medium"}
    )
    
    print(f"✅ Answer: {result.get('answer', 'No answer')}")
    print(f"🤖 Agent: {result.get('agent', 'Unknown')}")
    print(f"📚 Context: {result.get('context_used', {})}")
    
    # Test 4: Quiz request
    print("\n📝 Test 4: Quiz Request")
    print("Input: 'Generate a quiz about artificial intelligence'")
    
    result = process_study_query(
        "Generate a quiz about artificial intelligence",
        context={"mode": "easy", "count": 5}
    )
    
    print(f"✅ Answer: {result.get('answer', 'No answer')}")
    print(f"🤖 Agent: {result.get('agent', 'Unknown')}")
    
    # Test 5: Summary request
    print("\n📝 Test 5: Summary Request")
    print("Input: 'Summarize the key concepts of deep learning'")
    
    result = process_study_query(
        "Summarize the key concepts of deep learning",
        context={"mode": "simple"}
    )
    
    print(f"✅ Answer: {result.get('answer', 'No answer')}")
    print(f"🤖 Agent: {result.get('agent', 'Unknown')}")
    
    print("\n" + "=" * 50)
    print("🎉 AI Agent System Test Complete!")
    print("\nKey Features Demonstrated:")
    print("✅ Text preprocessing and cleaning")
    print("✅ Smart routing to specialized agents")
    print("✅ Mode-based personalization (easy/medium/exam)")
    print("✅ Context-aware processing")
    print("✅ Comprehensive response metadata")

if __name__ == "__main__":
    test_ai_agent()
