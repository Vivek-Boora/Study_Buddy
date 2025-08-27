#!/usr/bin/env python3
"""
Entry point for running the backend as a module.
This allows running: python -m backend
"""

if __name__ == "__main__":
    print("🚀 Starting Study Buddy Backend...")
    try:
        from backend.chroma_manager import chroma_manager
        from backend.orchestrator import StudyBuddyOrchestrator
        
        # Initialize core components
        print("✅ ChromaDB manager loaded successfully")
        orchestrator = StudyBuddyOrchestrator()
        print("✅ Study Buddy Orchestrator initialized")
        print("✅ Backend modules loaded successfully")
        print("💡 Use the orchestrator or chroma_manager directly in your application")
        
    except ImportError as e:
        print(f"❌ Failed to start backend - missing dependencies: {e}")
        print("💡 Try installing requirements: pip install -r requirements.txt")
