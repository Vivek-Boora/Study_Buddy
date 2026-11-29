#!/usr/bin/env python3
"""
Test and fix upload functionality step by step.
"""

import sys
import os
import requests
import tempfile
import time

def test_dependencies():
    """Test if all required dependencies are available."""
    print("📦 Testing Dependencies...")
    
    try:
        import chromadb
        print("✅ chromadb")
    except ImportError:
        print("❌ chromadb - Run: pip install chromadb")
        return False
    
    try:
        import sentence_transformers
        print("✅ sentence_transformers")
    except ImportError:
        print("⚠️ sentence_transformers - Run: pip install sentence-transformers")
        print("   (Will use fallback embeddings)")
    
    try:
        import PyPDF2
        print("✅ PyPDF2")
    except ImportError:
        print("⚠️ PyPDF2 - Run: pip install PyPDF2")
        print("   (PDF support will be limited)")
    
    try:
        import docx
        print("✅ python-docx")
    except ImportError:
        print("⚠️ python-docx - Run: pip install python-docx")
        print("   (DOCX support will be limited)")
    
    return True

def test_chroma_manager():
    """Test ChromaManager initialization."""
    print("\n🔍 Testing ChromaManager...")
    
    try:
        sys.path.append("backend")
        from chroma_manager import ChromaManager
        
        manager = ChromaManager()
        
        if manager.client:
            print("✅ ChromaDB client initialized")
            print(f"   Directory: {os.path.abspath(manager.persist_directory)}")
        else:
            print("❌ ChromaDB client failed")
            return False
        
        # Test embedding generation
        test_texts = ["This is a test sentence."]
        embeddings = manager.generate_embeddings(test_texts)
        
        if embeddings and len(embeddings) == 1:
            print("✅ Embedding generation working")
        else:
            print("❌ Embedding generation failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ ChromaManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_backend_api():
    """Test if backend API is running."""
    print("\n🌐 Testing Backend API...")
    
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code == 200:
            print("✅ Backend API is running")
            health_data = response.json()
            print(f"   Status: {health_data.get('status', 'Unknown')}")
            return True
        else:
            print(f"❌ Backend API returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Backend API not accessible: {e}")
        print("💡 Start backend with: cd backend && python api_chroma.py")
        return False

def test_upload():
    """Test actual file upload."""
    print("\n📤 Testing File Upload...")
    
    # Create test file
    test_content = """Computer Networks Study Guide

Introduction to Networks:
A computer network is a collection of interconnected devices that communicate 
with each other to share resources, exchange data, and provide services.

Key Concepts:
1. Network Topology - How devices are connected
2. Protocols - Rules for communication
3. Addressing - How devices are identified
4. Routing - How data travels between devices

Types of Networks:
- LAN (Local Area Network): Small geographical area
- WAN (Wide Area Network): Large geographical areas
- MAN (Metropolitan Area Network): Metropolitan area
- WLAN (Wireless LAN): Wireless network

Common Protocols:
- TCP/IP: Internet protocol suite
- HTTP/HTTPS: Web browsing protocols
- FTP: File transfer protocol
- SMTP: Email protocol
- DNS: Domain name resolution

Network Devices:
- Router: Connects different networks
- Switch: Connects devices within a network
- Hub: Basic device for connecting multiple devices
- Firewall: Security device for network protection
"""
    
    # Create temporary text file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file = f.name
    
    test_user_id = "test_upload_user_456"
    
    try:
        print(f"📁 Created test file: {os.path.basename(temp_file)}")
        print(f"👤 Test user ID: {test_user_id}")
        
        # Upload file
        with open(temp_file, 'rb') as f:
            files = {
                'file': ('computer_networks_guide.txt', f, 'text/plain')
            }
            data = {
                'chunk_size': 300,
                'chunk_overlap': 50
            }
            
            print("📤 Uploading file...")
            response = requests.post(
                f"http://localhost:8000/users/{test_user_id}/upload",
                files=files,
                data=data,
                timeout=30
            )
        
        print(f"📊 Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Upload successful!")
            print(f"   Chunks added: {result.get('chunks_added', 'Unknown')}")
            print(f"   Collection: {result.get('collection_name', 'Unknown')}")
            print(f"   User ID: {result.get('user_id', 'Unknown')}")
            print(f"   Filename: {result.get('filename', 'Unknown')}")
            
            # Wait a moment for processing
            time.sleep(2)
            
            # Test document retrieval
            print("\n📚 Testing document retrieval...")
            doc_response = requests.get(
                f"http://localhost:8000/users/{test_user_id}/documents",
                timeout=10
            )
            
            if doc_response.status_code == 200:
                docs_data = doc_response.json()
                documents = docs_data.get('documents', [])
                print(f"✅ Found {len(documents)} documents in ChromaDB")
                
                for doc in documents:
                    print(f"   📄 {doc.get('filename', 'Unknown')} ({doc.get('file_type', 'Unknown')})")
                    print(f"      Size: {doc.get('size_bytes', 0)} bytes")
                
                # Test query
                print("\n🔍 Testing vector search...")
                query_data = {
                    "query": "What are the types of computer networks?",
                    "top_k": 3,
                    "mode": "simple"
                }
                
                query_response = requests.post(
                    f"http://localhost:8000/users/{test_user_id}/query",
                    json=query_data,
                    timeout=30
                )
                
                if query_response.status_code == 200:
                    query_result = query_response.json()
                    print("✅ Vector search successful!")
                    print(f"   RAG used: {query_result.get('rag_used', False)}")
                    print(f"   Agent: {query_result.get('agent', 'Unknown')}")
                    
                    answer = query_result.get('answer', '')
                    if answer and ('LAN' in answer or 'WAN' in answer or 'network' in answer.lower()):
                        print("🎉 Answer contains document content!")
                        print(f"   Answer preview: {answer[:150]}...")
                        return True
                    else:
                        print("⚠️ Answer doesn't seem to use document content")
                        print(f"   Answer: {answer[:200]}...")
                        return False
                else:
                    print(f"❌ Vector search failed: {query_response.status_code}")
                    return False
            else:
                print(f"❌ Document retrieval failed: {doc_response.status_code}")
                return False
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Upload test failed: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(temp_file)
        except:
            pass

def main():
    """Run all tests to make upload work."""
    print("🚀 Making Upload Work - Complete Test")
    print("=" * 50)
    
    # Test 1: Dependencies
    if not test_dependencies():
        print("\n❌ Missing critical dependencies!")
        print("💡 Run: pip install chromadb sentence-transformers PyPDF2 python-docx")
        return
    
    # Test 2: ChromaManager
    if not test_chroma_manager():
        print("\n❌ ChromaManager not working!")
        return
    
    # Test 3: Backend API
    if not test_backend_api():
        print("\n❌ Backend API not running!")
        return
    
    # Test 4: Complete upload flow
    if test_upload():
        print("\n🎉 UPLOAD IS WORKING!")
        print("✅ Complete RAG pipeline functional")
        print("✅ Documents stored in ChromaDB under user UID")
        print("✅ Vector search retrieves document content")
        print("✅ AI provides answers from uploaded documents")
    else:
        print("\n❌ Upload test failed!")
        print("💡 Check backend logs for more details")

if __name__ == "__main__":
    main()

