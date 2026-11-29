#!/usr/bin/env python3
"""
Test text extraction functionality to debug upload failures.
"""

import sys
import os
import tempfile

def test_text_extraction():
    """Test text extraction with different file types."""
    
    print("🧪 Testing Text Extraction")
    print("=" * 40)
    
    # Add backend to path
    sys.path.append("backend")
    
    try:
        from chroma_manager import ChromaManager
        manager = ChromaManager()
        
        if not manager.client:
            print("❌ ChromaManager not initialized")
            return False
        
        print("✅ ChromaManager initialized")
        
        # Test 1: Text file extraction
        print("\n1. Testing text file extraction...")
        
        test_content = """Computer Networks Study Guide

Chapter 1: Introduction
A computer network is a collection of interconnected devices that communicate with each other to share resources and exchange data.

Key Topics:
- Network topology
- Protocols (TCP/IP, HTTP, FTP)
- Network devices (routers, switches)
- Security considerations

Chapter 2: Network Types
1. LAN (Local Area Network)
2. WAN (Wide Area Network)  
3. MAN (Metropolitan Area Network)
"""
        
        # Create temporary text file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write(test_content)
            temp_txt_file = f.name
        
        try:
            extracted_text = manager._extract_text_from_file(temp_txt_file)
            
            if extracted_text and not extracted_text.startswith("Error:"):
                print(f"✅ Text extraction successful: {len(extracted_text)} characters")
                print(f"   Preview: {extracted_text[:100]}...")
                
                # Test chunking
                chunks = manager._create_chunks(extracted_text, chunk_size=200, overlap=50)
                print(f"✅ Text chunking successful: {len(chunks)} chunks")
                
                # Test embedding generation
                embeddings = manager.generate_embeddings(chunks[:2])  # Test first 2 chunks
                if embeddings and len(embeddings) == 2:
                    print(f"✅ Embedding generation successful: {len(embeddings)} embeddings")
                    
                    # Test full add_document
                    print("\n2. Testing full document addition...")
                    result = manager.add_document(
                        user_id="test_user_extraction",
                        file_path=temp_txt_file,
                        original_filename="test_networks.txt",
                        chunk_size=200,
                        chunk_overlap=50
                    )
                    
                    if result["success"]:
                        print(f"✅ Full document addition successful!")
                        print(f"   Chunks added: {result['chunks_added']}")
                        print(f"   Collection: {result['collection_name']}")
                        return True
                    else:
                        print(f"❌ Document addition failed: {result['message']}")
                        return False
                else:
                    print("❌ Embedding generation failed")
                    return False
            else:
                print(f"❌ Text extraction failed: {extracted_text}")
                return False
                
        finally:
            # Clean up
            try:
                os.unlink(temp_txt_file)
            except:
                pass
                
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_with_real_upload():
    """Test with actual upload API."""
    
    print("\n🌐 Testing with Backend API")
    print("=" * 40)
    
    import requests
    
    # Check if backend is running
    try:
        response = requests.get("http://localhost:8000/health", timeout=5)
        if response.status_code != 200:
            print("❌ Backend not running")
            return False
        print("✅ Backend is running")
    except:
        print("❌ Backend not accessible")
        return False
    
    # Create test file
    test_content = """Network Security Fundamentals

Overview:
Network security involves protecting network infrastructure, data transmission, and connected devices from threats.

Key Concepts:
1. Firewall protection
2. Encryption protocols
3. Access control
4. Intrusion detection
5. Security monitoring

Common Threats:
- Malware attacks
- Phishing attempts  
- Man-in-the-middle attacks
- DDoS attacks
- Data breaches

Best Practices:
- Regular security updates
- Strong authentication
- Network segmentation
- Security awareness training
"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        temp_file = f.name
    
    try:
        print("📤 Testing upload via API...")
        
        with open(temp_file, 'rb') as f:
            files = {
                'file': ('network_security.txt', f, 'text/plain')
            }
            data = {
                'chunk_size': 250,
                'chunk_overlap': 50
            }
            
            response = requests.post(
                "http://localhost:8000/users/test_extraction_user/upload",
                files=files,
                data=data,
                timeout=30
            )
        
        print(f"📊 Response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ API upload successful!")
            print(f"   Chunks: {result.get('chunks_added', 'Unknown')}")
            print(f"   Collection: {result.get('collection_name', 'Unknown')}")
            return True
        else:
            print(f"❌ API upload failed: {response.status_code}")
            print(f"   Error: {response.text}")
            return False
            
    finally:
        try:
            os.unlink(temp_file)
        except:
            pass

def main():
    """Run all text extraction tests."""
    print("🚀 Text Extraction Debug Tool")
    print("=" * 50)
    
    # Test direct extraction
    extraction_ok = test_text_extraction()
    
    if extraction_ok:
        print("\n🎉 Text extraction is working!")
        
        # Test with API
        api_ok = test_with_real_upload()
        
        if api_ok:
            print("\n🎉 Complete upload pipeline is working!")
        else:
            print("\n⚠️ Text extraction works but API upload has issues")
    else:
        print("\n❌ Text extraction is broken - this is the upload problem!")

if __name__ == "__main__":
    main()



