#!/usr/bin/env python3
"""
Debug startup script for StudyBuddy Backend
This script will help identify startup issues
"""

import sys
import os
import traceback

def test_imports():
    """Test all critical imports."""
    print("🧪 Testing Critical Imports...")
    print("=" * 50)
    
    # Test basic imports
    try:
        import fastapi
        print("✅ FastAPI imported successfully")
    except Exception as e:
        print(f"❌ FastAPI import failed: {e}")
        return False
    
    try:
        import uvicorn
        print("✅ Uvicorn imported successfully")
    except Exception as e:
        print(f"❌ Uvicorn import failed: {e}")
        return False
    
    # Test backend modules
    backend_path = os.path.join(os.path.dirname(__file__), "backend")
    sys.path.append(backend_path)
    
    try:
        from chroma_manager import ChromaManager
        print("✅ ChromaManager imported successfully")
    except Exception as e:
        print(f"❌ ChromaManager import failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")
    
    try:
        from conversation_manager import ConversationManager
        print("✅ ConversationManager imported successfully")
    except Exception as e:
        print(f"❌ ConversationManager import failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        print("✅ StudyBuddyOrchestrator imported successfully")
    except Exception as e:
        print(f"❌ StudyBuddyOrchestrator import failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")
    
    return True

def test_initialization():
    """Test manager initialization."""
    print("\n🚀 Testing Manager Initialization...")
    print("=" * 50)
    
    backend_path = os.path.join(os.path.dirname(__file__), "backend")
    sys.path.append(backend_path)
    
    try:
        from chroma_manager import ChromaManager
        print("Initializing ChromaManager...")
        chroma = ChromaManager()
        print("✅ ChromaManager initialized successfully")
    except Exception as e:
        print(f"❌ ChromaManager initialization failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")
    
    try:
        from conversation_manager import ConversationManager
        print("Initializing ConversationManager...")
        conv = ConversationManager()
        print("✅ ConversationManager initialized successfully")
    except Exception as e:
        print(f"❌ ConversationManager initialization failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")
    
    try:
        from orchestrator import StudyBuddyOrchestrator
        print("Initializing StudyBuddyOrchestrator...")
        orch = StudyBuddyOrchestrator()
        print("✅ StudyBuddyOrchestrator initialized successfully")
    except Exception as e:
        print(f"❌ StudyBuddyOrchestrator initialization failed: {e}")
        print(f"   Error details: {traceback.format_exc()}")

def main():
    """Main debug function."""
    print("🔍 StudyBuddy Backend Debug Startup")
    print("=" * 60)
    
    # Test imports
    if not test_imports():
        print("\n❌ Critical imports failed. Cannot proceed.")
        return
    
    # Test initialization
    test_initialization()
    
    print("\n🎯 Debug Complete!")
    print("If you see any ❌ errors above, those are the issues causing crashes.")
    print("Fix those import/initialization errors and the backend should work.")

if __name__ == "__main__":
    main()
