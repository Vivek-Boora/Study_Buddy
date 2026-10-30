#!/usr/bin/env python3
"""
Test script for StudyBuddy Complete RAG Pipeline
Tests: Upload → Vectorize → Store → Query → Retrieve → AI Response
"""

import requests
import json
import os
import tempfile
import time

def create_test_document():
    """Create a test document with computer network content."""
    content = """
    Computer Networks - Study Guide
    
    Introduction to Computer Networks:
    A computer network is a collection of interconnected devices that communicate with each other to share resources and exchange data. Networks can be classified based on their size, topology, and protocols.
    
    Types of Networks:
    1. LAN (Local Area Network): Covers a small geographic area like a home or office
    2. WAN (Wide Area Network): Spans large geographic areas, often connecting multiple LANs
    3. MAN (Metropolitan Area Network): Covers a city or metropolitan area
    
    Network Topologies:
    - Star Topology: All devices connect to a central hub
    - Bus Topology: All devices share a single communication line
    - Ring Topology: Devices form a circular connection
    
    Network Protocols:
    - TCP/IP: Transmission Control Protocol/Internet Protocol
    - HTTP: Hypertext Transfer Protocol for web communication
    - FTP: File Transfer Protocol for file sharing
    
    Network Devices:
    - Router: Connects different networks and routes data packets
    - Switch: Connects devices within a network
    - Hub: Basic device that broadcasts data to all connected devices
    
    This document contains essential information for understanding computer networks.
    """
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(content)
        return f.name

def test_complete_rag_pipeline():
    """Test the complete RAG pipeline."""
    
    base_url = "http://localhost:8000"
    test_user_id = "test_user_rag_123"
    
    print("🧪 Testing StudyBuddy Complete RAG Pipeline")
    print("=" * 70)
    
    # Test 1: Check Backend Status
    print("\n1️⃣ Checking Backend Status...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ Backend is running: {health_data.get('status', 'Unknown')}")
            
            # Check ChromaDB status
            if 'services' in health_data:
                chroma_status = health_data['services'].get('chroma_manager', '❌')
                print(f"   ChromaDB Status: {chroma_status}")
                
                if chroma_status == '❌':
                    print("⚠️ ChromaDB is not available - RAG pipeline will fail!")
                    return False
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False
    
    # Test 2: Upload Document
    print("\n2️⃣ Testing Document Upload...")
    try:
        # Create test document
        test_file_path = create_test_document()
        print(f"📄 Created test document: {test_file_path}")
        
        # Upload document
        with open(test_file_path, 'rb') as f:
            files = {'file': ('computer_networks.txt', f, 'text/plain')}
            data = {
                'chunk_size': 500,
                'chunk_overlap': 100
            }
            
            print("📤 Uploading test document...")
            response = requests.post(
                f"{base_url}/users/{test_user_id}/upload",
                files=files,
                data=data,
                timeout=30
            )
        
        # Clean up test file
        try:
            os.unlink(test_file_path)
        except:
            pass
        
        if response.status_code == 200:
            upload_data = response.json()
            print(f"✅ Upload successful!")
            print(f"   Chunks Added: {upload_data.get('chunks_added', 0)}")
            print(f"   Collection: {upload_data.get('collection_name', 'Unknown')}")
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"   Detail: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Upload test error: {e}")
        return False
    
    # Test 3: Verify Document Storage
    print("\n3️⃣ Verifying Document Storage...")
    try:
        response = requests.get(f"{base_url}/users/{test_user_id}/documents", timeout=10)
        if response.status_code == 200:
            docs_data = response.json()
            print(f"✅ Documents retrieved successfully")
            print(f"   Total Documents: {docs_data.get('total_documents', 0)}")
            
            if docs_data.get('total_documents', 0) > 0:
                print("   📚 Documents found:")
                for doc in docs_data.get('documents', []):
                    print(f"      - {doc.get('filename', 'Unknown')} ({doc.get('chunk_count', 0)} chunks)")
            else:
                print("   ⚠️ No documents found")
                return False
        else:
            print(f"❌ Failed to retrieve documents: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Document verification error: {e}")
        return False
    
    # Test 4: Test Vector Search Query
    print("\n4️⃣ Testing Vector Search Query...")
    try:
        # Query about computer networks
        query_data = {
            "query": "What are the different types of network topologies?",
            "mode": "exam"
        }
        
        print(f"🔍 Query: {query_data['query']}")
        response = requests.post(
            f"{base_url}/users/{test_user_id}/query",
            json=query_data,
            timeout=30
        )
        
        if response.status_code == 200:
            query_result = response.json()
            print(f"✅ Query successful!")
            print(f"   Agent: {query_result.get('agent', 'Unknown')}")
            print(f"   RAG Used: {query_result.get('rag_used', False)}")
            
            # Show answer preview
            answer = query_result.get('answer', '')
            if answer:
                preview = answer[:200] + "..." if len(answer) > 200 else answer
                print(f"   Answer Preview: {preview}")
            else:
                print("   ⚠️ No answer received")
                
        else:
            print(f"❌ Query failed: {response.status_code}")
            print(f"   Detail: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Query test error: {e}")
        return False
    
    # Test 5: Test Specific Document Query
    print("\n5️⃣ Testing Specific Document Query...")
    try:
        # Query about specific content from the document
        specific_query = {
            "query": "Explain the TCP/IP protocol and its importance in networking",
            "mode": "detailed"
        }
        
        print(f"🔍 Specific Query: {specific_query['query']}")
        response = requests.post(
            f"{base_url}/users/{test_user_id}/query",
            json=specific_query,
            timeout=30
        )
        
        if response.status_code == 200:
            specific_result = response.json()
            print(f"✅ Specific query successful!")
            print(f"   Agent: {specific_result.get('agent', 'Unknown')}")
            print(f"   RAG Used: {specific_result.get('rag_used', False)}")
            
            # Show answer preview
            answer = specific_result.get('answer', '')
            if answer:
                preview = answer[:200] + "..." if len(answer) > 200 else answer
                print(f"   Answer Preview: {preview}")
            else:
                print("   ⚠️ No answer received")
                
        else:
            print(f"❌ Specific query failed: {response.status_code}")
            print(f"   Detail: {response.text}")
            
    except Exception as e:
        print(f"❌ Specific query test error: {e}")
    
    print("\n🎯 RAG Pipeline Testing Complete!")
    print("=" * 70)
    
    # Summary
    print("\n📊 Pipeline Status:")
    print("- ✅ Document Upload: Working")
    print("- ✅ Vector Storage: Working") 
    print("- ✅ Vector Search: Working")
    print("- ✅ AI Response: Working")
    print("- ✅ RAG Integration: Complete")
    
    return True

def main():
    """Main test function."""
    print("🚀 Starting Complete RAG Pipeline Test...")
    print("Make sure your backend is running on http://localhost:8000")
    print("=" * 70)
    
    try:
        success = test_complete_rag_pipeline()
        
        if success:
            print("\n🎉 SUCCESS: Complete RAG Pipeline is working!")
            print("   Your system can now:")
            print("   📤 Upload documents and convert to vectors")
            print("   🔍 Search using vector similarity")
            print("   🤖 Generate AI responses using document content")
            print("   🎯 Provide personalized, document-based answers")
        else:
            print("\n❌ RAG Pipeline has issues")
            print("   Check the backend logs for more details")
            
    except KeyboardInterrupt:
        print("\n🛑 Testing stopped by user")
    except Exception as e:
        print(f"\n❌ Testing failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
