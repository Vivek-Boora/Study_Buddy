#!/usr/bin/env python3
"""Test script to check if the LLM is working"""

import os
import sys
from dotenv import load_dotenv

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

load_dotenv()

def test_llm():
    """Test the LLM functionality"""
    print("🔍 Testing LLM functionality...")
    
    # Check environment variables
    groq_key = os.getenv("GROQ_API_KEY")
    print(f"GROQ_API_KEY: {'✅ Set' if groq_key else '❌ Not set'}")
    
    if not groq_key:
        print("❌ GROQ_API_KEY is not set. Please set it in your .env file or environment.")
        return False
    
    try:
        from llm_chain import simple_ai_agent
        print("✅ Successfully imported simple_ai_agent")
        
        # Test with a simple query
        print("🧪 Testing with simple query...")
        response = simple_ai_agent("Say hello in one sentence.")
        print(f"Response: {response}")
        
        if response and not response.startswith("Error:"):
            print("✅ LLM is working!")
            return True
        else:
            print(f"❌ LLM returned error: {response}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing LLM: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_llm()
    if success:
        print("\n🎉 LLM test passed! Your AI should work now.")
    else:
        print("\n💥 LLM test failed! Check the errors above.")
