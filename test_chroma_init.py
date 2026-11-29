#!/usr/bin/env python3
"""
Test ChromaManager initialization to debug upload issues.
"""

import sys
import os

# Add backend to path
sys.path.append("backend")

def test_chroma_manager():
    """Test if ChromaManager can be imported and initialized."""
    
    print("🧪 Testing ChromaManager Initialization")
    print("=" * 50)
    
    # Test 1: Import ChromaManager
    print("1. Testing ChromaManager import...")
    try:
        from chroma_manager import ChromaManager
        print("✅ ChromaManager imported successfully")
    except Exception as e:
        print(f"❌ Failed to import ChromaManager: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 2: Initialize ChromaManager
    print("\n2. Testing ChromaManager initialization...")
    try:
        manager = ChromaManager()
        print("✅ ChromaManager created")
    except Exception as e:
        print(f"❌ Failed to create ChromaManager: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Test 3: Check client
    print("\n3. Testing ChromaDB client...")
    if manager.client:
        print("✅ ChromaDB client initialized")
        print(f"   Directory: {manager.persist_directory}")
    else:
        print("❌ ChromaDB client is None")
        return False
    
    # Test 4: Check embedding model
    print("\n4. Testing embedding model...")
    if manager.embedding_model:
        print("✅ Embedding model initialized")
    else:
        print("⚠️  Embedding model is None (will use fallback)")
    
    # Test 5: Test user collection creation
    print("\n5. Testing user collection creation...")
    test_user_id = "test_user_123"
    try:
        collection = manager._get_user_collection(test_user_id)
        if collection:
            print(f"✅ User collection created: user_{test_user_id}_documents")
        else:
            print("❌ Failed to create user collection")
            return False
    except Exception as e:
        print(f"❌ User collection creation failed: {e}")
        return False
    
    # Test 6: Test add_document method exists
    print("\n6. Testing add_document method...")
    if hasattr(manager, 'add_document'):
        print("✅ add_document method exists")
    else:
        print("❌ add_document method missing")
        return False
    
    print("\n" + "=" * 50)
    print("🎉 ChromaManager initialization test passed!")
    return True

def test_dependencies():
    """Test if required dependencies are available."""
    
    print("\n📦 Testing Dependencies")
    print("=" * 30)
    
    dependencies = [
        "chromadb",
        "sentence_transformers", 
        "PyPDF2",
        "docx",
        "numpy"
    ]
    
    failed = []
    
    for dep in dependencies:
        try:
            __import__(dep)
            print(f"✅ {dep}")
        except ImportError:
            print(f"❌ {dep} - NOT INSTALLED")
            failed.append(dep)
    
    if failed:
        print(f"\n💡 Install missing dependencies:")
        print(f"   pip install {' '.join(failed)}")
        return False
    
    return True

def main():
    """Run all tests."""
    print("🚀 ChromaManager Debug Tool")
    print("=" * 50)
    
    # Test dependencies first
    deps_ok = test_dependencies()
    if not deps_ok:
        print("\n❌ Dependency issues detected. Fix these first.")
        return
    
    # Test ChromaManager
    manager_ok = test_chroma_manager()
    
    if manager_ok:
        print("\n🎉 ChromaManager is working correctly!")
        print("✅ The upload issue might be elsewhere (API, network, etc.)")
    else:
        print("\n❌ ChromaManager has issues - this is likely the upload problem!")

if __name__ == "__main__":
    main()
