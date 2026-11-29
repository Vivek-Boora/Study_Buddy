#!/usr/bin/env python3
"""
Simple test to verify document upload and ChromaDB storage.
"""

import requests
import tempfile
import os

def test_upload():
    """Test document upload to verify ChromaDB storage."""
    
    print("🧪 Testing Document Upload to ChromaDB")
    print("=" * 50)
    
    # Create test document
    test_content = """
Computer Networks Guide

What is a Computer Network?
A computer network is a collection of interconnected devices that communicate 
with each other to share resources, exchange data, and provide services.

Types of Networks:
1. LAN (Local Area Network) - Small geographical area
2. WAN (Wide Area Network) - Large geographical areas  
3. MAN (Metropolitan Area Network) - Metropolitan area

Network Protocols:
- TCP/IP: Internet protocol suite
- HTTP: Web browsing protocol
- FTP: File transfer protocol
"""
    
    # Create temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file = f.name
    
    test_user_id = "test_upload_user_123"
    
    try:
        print(f"1. Testing upload for user: {test_user_id}")
        
        # Test upload
        with open(temp_file, 'rb') as f:
            files = {
                'file': ('computer_networks.txt', f, 'text/plain')
            }
            
            response = requests.post(
                f"http://localhost:8000/users/{test_user_id}/upload",
                files=files,
                timeout=30
            )
        
        print(f"Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Upload successful!")
            print(f"   Chunks added: {result.get('chunks_added', 'Unknown')}")
            print(f"   Collection: {result.get('collection_name', 'Unknown')}")
            print(f"   User ID: {result.get('user_id', 'Unknown')}")
            
            # Test document retrieval
            print("\n2. Testing document retrieval...")
            doc_response = requests.get(f"http://localhost:8000/users/{test_user_id}/documents")
            
            if doc_response.status_code == 200:
                docs = doc_response.json()
                documents = docs.get('documents', [])
                print(f"✅ Found {len(documents)} documents in ChromaDB")
                
                for doc in documents:
                    print(f"   📄 {doc.get('filename', 'Unknown')}")
                    
                return True
            else:
                print(f"❌ Document retrieval failed: {doc_response.status_code}")
                return False
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"Error: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False
    finally:
        # Clean up
        try:
            os.unlink(temp_file)
        except:
            pass

if __name__ == "__main__":
    print("🚀 Quick Upload Test")
    print("Make sure backend is running first!")
    print()
    
    success = test_upload()
    
    if success:
        print("\n🎉 Upload and ChromaDB storage working!")
    else:
        print("\n❌ Upload test failed - check backend logs")

