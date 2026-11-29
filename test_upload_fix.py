#!/usr/bin/env python3
"""
Test script to diagnose and fix upload issues.
"""

import sys
import os

def test_imports():
    """Test if all required libraries for document processing are available."""
    print("🧪 Testing Document Processing Dependencies...")
    print("=" * 50)
    
    dependencies = [
        ("PyPDF2", "PDF processing"),
        ("docx", "DOCX processing"),  
        ("sentence_transformers", "Text embeddings"),
        ("chromadb", "Vector database"),
        ("torch", "PyTorch for ML"),
        ("transformers", "Hugging Face transformers")
    ]
    
    failed_imports = []
    
    for module_name, description in dependencies:
        try:
            __import__(module_name)
            print(f"✅ {module_name:<20} - {description}")
        except ImportError as e:
            print(f"❌ {module_name:<20} - {description}")
            print(f"   Error: {e}")
            failed_imports.append(module_name)
    
    return len(failed_imports) == 0

def test_chroma_manager():
    """Test ChromaManager functionality."""
    print("\n🔍 Testing ChromaManager...")
    try:
        sys.path.append("backend")
        from chroma_manager import ChromaManager
        
        # Test initialization
        manager = ChromaManager()
        
        if manager.client:
            print("✅ ChromaDB client initialized")
        else:
            print("❌ ChromaDB client failed to initialize")
            return False
            
        if manager.embedding_model:
            print("✅ Embedding model initialized")
        else:
            print("⚠️  Embedding model not available (will use fallback)")
            
        # Test text extraction methods
        print("\n📄 Testing text extraction methods...")
        
        # Test PDF extraction method exists
        if hasattr(manager, '_extract_text_from_pdf'):
            print("✅ PDF extraction method available")
        else:
            print("❌ PDF extraction method missing")
            
        # Test DOCX extraction method exists  
        if hasattr(manager, '_extract_text_from_docx'):
            print("✅ DOCX extraction method available")
        else:
            print("❌ DOCX extraction method missing")
            
        print("✅ ChromaManager basic functionality working")
        return True
        
    except Exception as e:
        print(f"❌ ChromaManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all tests."""
    print("🚀 Study Buddy Upload Diagnostic Tool")
    print("=" * 50)
    
    # Test imports
    imports_ok = test_imports()
    
    if not imports_ok:
        print("\n💡 To fix missing dependencies, run:")
        print("   python install_missing_deps.py")
        print("   # OR")
        print("   pip install -r requirements_mongodb.txt")
        return
    
    # Test ChromaManager
    chroma_ok = test_chroma_manager()
    
    if chroma_ok and imports_ok:
        print("\n🎉 All tests passed! Upload should work now.")
        print("🔄 Restart your backend and try uploading again.")
    else:
        print("\n⚠️  Some issues detected. Check the errors above.")

if __name__ == "__main__":
    main()
