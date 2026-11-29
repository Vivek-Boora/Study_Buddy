#!/usr/bin/env python3
"""
Test script for Typo Tolerance and Preprocessing Features
Demonstrates the enhanced personalization agent capabilities
"""

import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

def test_typo_tolerance():
    """Test the typo tolerance and preprocessing features."""
    
    print("🧪 Testing Typo Tolerance and Preprocessing Features")
    print("=" * 60)
    
    try:
        from agents.personalization_agent import PersonalizationAgent
        
        # Initialize the agent
        agent = PersonalizationAgent()
        print("✅ Personalization Agent initialized")
        
        # Test queries with typos
        test_queries = [
            "what is neurl netwrok",
            "explain algoritm theory",
            "how to study artifical inteligence",
            "what is computor programing",
            "explain databse concepts",
            "neural netwrok for beginers"
        ]
        
        print("\n🔍 Testing Query Preprocessing:")
        print("-" * 40)
        
        for query in test_queries:
            print(f"\n📝 Original Query: '{query}'")
            
            # Preprocess the query
            result = agent.preprocess_query(query)
            
            print(f"🔧 Processed Query: '{result['processed_query']}'")
            
            if result['corrections']:
                print("✅ Corrections Made:")
                for correction in result['corrections']:
                    print(f"   • {correction}")
            
            if result['expansions']:
                print("📚 Query Expansions:")
                for expansion in result['expansions']:
                    print(f"   • {expansion}")
            
            if result['patterns_found']:
                print("🎯 Patterns Detected:")
                for pattern in result['patterns_found']:
                    print(f"   • {pattern}")
            
            if result['fuzzy_variations']:
                print("🔍 Fuzzy Variations Generated:")
                for i, variation in enumerate(result['fuzzy_variations'][:3]):
                    print(f"   • {variation}")
        
        # Test query enhancement
        print("\n🚀 Testing Query Enhancement:")
        print("-" * 40)
        
        test_context = {
            "mode": "exam",
            "username": "test_user",
            "user_id": "test_user"
        }
        
        enhanced_query = agent.enhance_query_with_context(
            "explain neural networks", test_context
        )
        print(f"Enhanced Query: {enhanced_query}")
        
        # Test query suggestions
        print("\n💡 Testing Query Suggestions:")
        print("-" * 40)
        
        suggestions = agent.get_query_suggestions("explain AI", test_context)
        for suggestion in suggestions:
            print(f"💡 {suggestion}")
        
        print("\n✅ All tests completed successfully!")
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure you're in the project root directory")
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_typo_tolerance()
