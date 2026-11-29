#!/usr/bin/env python3
"""
Debug script to test document upload and storage in ChromaDB.
"""

import sys
import os
import requests
import tempfile
import time

def test_upload_directly():
    """Test uploading directly to the backend API."""
    
    print("🔍 Testing Document Upload to Backend API")
    print("=" * 50)
    
    # Test backend health first
    try:
        print("1. Testing backend health...")
        response = requests.get("http://localhost:8000/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print("✅ Backend is running")
            print(f"   ChromaDB: {health_data.get('chroma_manager', 'Unknown')}")
            print(f"   Orchestrator: {health_data.get('orchestrator_instance', 'Unknown')}")
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        print("💡 Make sure backend is running: cd backend && python api_chroma.py")
        return False
    
    # Create test document
    print("\n2. Creating test document...")
    test_content = """Computer Networks Study Guide

Chapter 1: Introduction to Networks
A computer network is a collection of interconnected devices that communicate with each other to share resources, exchange data, and provide services. Networks enable resource sharing, communication, and distributed computing.

Types of Networks:
1. LAN (Local Area Network) - covers a small geographical area like a building
2. WAN (Wide Area Network) - covers large geographical areas across cities or countries  
3. MAN (Metropolitan Area Network) - covers a city or metropolitan area

Network Topologies:
- Bus Topology: All devices connected to a single communication line
- Star Topology: All devices connected to a central hub or switch
- Ring Topology: Devices connected in a circular fashion
- Mesh Topology: Every device connected to every other device

Network Protocols:
- TCP/IP: Fundamental protocol suite for internet communication
- HTTP/HTTPS: Web browsing protocols
- FTP: File transfer protocol
- SMTP: Email transmission protocol
"""
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file_path = f.name
    
    print(f"✅ Test document created: {os.path.basename(temp_file_path)}")
    
    # Test upload
    print("\n3. Testing document upload...")
    test_user_id = "debug_test_user_123"
    
    try:
        with open(temp_file_path, 'rb') as f:
            files = {
                'file': ('computer_networks_guide.txt', f, 'text/plain')
            }
            data = {
                'chunk_size': 500,
                'chunk_overlap': 50
            }
            
            print(f"📤 Uploading to /users/{test_user_id}/upload...")
            response = requests.post(
                f"http://localhost:8000/users/{test_user_id}/upload",
                files=files,
                data=data,
                timeout=60
            )
            
            print(f"📊 Response Status: {response.status_code}")
            print(f"📋 Response Headers: {dict(response.headers)}")
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Upload successful!")
                print(f"   Chunks added: {result.get('chunks_added', 'Unknown')}")
                print(f"   Collection: {result.get('collection_name', 'Unknown')}")
                print(f"   Filename: {result.get('filename', 'Unknown')}")
                return test_user_id
            else:
                print(f"❌ Upload failed!")
                print(f"   Status: {response.status_code}")
                print(f"   Response: {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ Upload request failed: {e}")
        return None
    finally:
        # Clean up temp file
        try:
            os.unlink(temp_file_path)
        except:
            pass

def test_document_retrieval(user_id):
    """Test if uploaded document can be retrieved."""
    
    print(f"\n4. Testing document retrieval for user {user_id}...")
    
    try:
        # Check documents endpoint
        response = requests.get(f"http://localhost:8000/users/{user_id}/documents", timeout=10)
        
        if response.status_code == 200:
            docs_data = response.json()
            documents = docs_data.get('documents', [])
            print(f"✅ Found {len(documents)} documents")
            
            for doc in documents:
                print(f"   📄 {doc.get('filename', 'Unknown')} ({doc.get('file_type', 'Unknown')})")
                print(f"      Size: {doc.get('size_bytes', 0)} bytes")
                print(f"      Upload time: {doc.get('upload_time', 'Unknown')}")
            
            return len(documents) > 0
        else:
            print(f"❌ Document retrieval failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Document retrieval request failed: {e}")
        return False

def test_vector_search(user_id):
    """Test vector search on uploaded documents."""
    
    print(f"\n5. Testing vector search for user {user_id}...")
    
    try:
        query_data = {
            "query": "What are the different types of computer networks?",
            "top_k": 3,
            "mode": "simple"
        }
        
        response = requests.post(
            f"http://localhost:8000/users/{user_id}/query",
            json=query_data,
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Vector search successful!")
            print(f"   Query: {result.get('query', 'Unknown')}")
            print(f"   RAG used: {result.get('rag_used', False)}")
            print(f"   Agent: {result.get('agent', 'Unknown')}")
            
            answer = result.get('answer', '')
            if answer:
                print(f"   Answer preview: {answer[:200]}...")
                
                # Check if answer mentions uploaded content
                if 'LAN' in answer or 'WAN' in answer or 'network' in answer.lower():
                    print("🎉 Answer appears to use uploaded document content!")
                    return True
                else:
                    print("⚠️  Answer doesn't seem to use uploaded document content")
                    return False
            else:
                print("❌ No answer received")
                return False
        else:
            print(f"❌ Vector search failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Vector search request failed: {e}")
        return False

def main():
    """Run all upload tests."""
    print("🚀 Study Buddy Upload Debug Tool")
    print("=" * 50)
    
    # Test upload
    user_id = test_upload_directly()
    if not user_id:
        print("\n❌ Upload test failed. Check backend logs.")
        return
    
    # Wait a moment for processing
    print("\n⏳ Waiting for processing...")
    time.sleep(3)
    
    # Test retrieval
    docs_found = test_document_retrieval(user_id)
    if not docs_found:
        print("\n❌ Document not stored properly in ChromaDB.")
        return
    
    # Test vector search
    search_works = test_vector_search(user_id)
    
    print("\n" + "=" * 50)
    
    if search_works:
        print("🎉 UPLOAD AND RAG PIPELINE WORKING!")
        print("✅ Documents are being stored and searched properly")
    else:
        print("⚠️  Upload works but RAG search has issues")
        print("💡 Check backend logs for vector search problems")

if __name__ == "__main__":
    main()
