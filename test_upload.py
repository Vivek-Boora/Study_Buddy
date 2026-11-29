#!/usr/bin/env python3
"""
Test script for StudyBuddy Upload Functionality
Tests the upload endpoint to ensure documents are being processed correctly
"""

import requests
import json
import os
import tempfile

def create_test_pdf():
    """Create a simple test PDF file."""
    try:
        # Create a simple text file first
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("This is a test document for StudyBuddy.\n")
            f.write("It contains some sample text to test the upload functionality.\n")
            f.write("This should be processed and stored in ChromaDB.\n")
            f.write("The text will be chunked and embedded for later retrieval.\n")
            temp_txt = f.name
        
        # For now, we'll use the text file as our test document
        # In a real scenario, you'd convert this to PDF
        return temp_txt
    except Exception as e:
        print(f"❌ Failed to create test file: {e}")
        return None

def test_upload_endpoint():
    """Test the upload endpoint."""
    
    base_url = "http://localhost:8000"
    test_user_id = "test_user_123"
    
    print("🧪 Testing StudyBuddy Upload Functionality")
    print("=" * 60)
    
    # Test 1: Check if backend is running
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
                    print("⚠️ ChromaDB is not available - uploads will fail!")
                    return False
        else:
            print(f"❌ Backend health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Cannot connect to backend: {e}")
        return False
    
    # Test 2: Check upload endpoint
    print("\n2️⃣ Testing Upload Endpoint...")
    try:
        # Create test file
        test_file_path = create_test_pdf()
        if not test_file_path:
            print("❌ Failed to create test file")
            return False
        
        print(f"📄 Created test file: {test_file_path}")
        
        # Prepare upload data
        with open(test_file_path, 'rb') as f:
            files = {'file': ('test_document.txt', f, 'text/plain')}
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
            print(f"   Message: {upload_data.get('message', 'Unknown')}")
            print(f"   Chunks Added: {upload_data.get('chunks_added', 0)}")
            print(f"   Collection: {upload_data.get('collection_name', 'Unknown')}")
            return True
        elif response.status_code == 503:
            print("⚠️ Upload failed: Service temporarily unavailable")
            print(f"   Detail: {response.text}")
            return False
        else:
            print(f"❌ Upload failed: {response.status_code}")
            print(f"   Detail: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Upload test error: {e}")
        return False
    
    # Test 3: Verify document was stored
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
                return True
            else:
                print("   ⚠️ No documents found - upload may have failed")
                return False
        else:
            print(f"❌ Failed to retrieve documents: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Document verification error: {e}")
        return False

def main():
    """Main test function."""
    print("🚀 Starting Upload Functionality Test...")
    print("Make sure your backend is running on http://localhost:8000")
    print("=" * 60)
    
    try:
        success = test_upload_endpoint()
        
        print("\n🎯 Test Results:")
        print("=" * 30)
        if success:
            print("✅ Upload functionality is working correctly!")
            print("   Documents are being processed and stored in ChromaDB")
        else:
            print("❌ Upload functionality has issues")
            print("   Check the backend logs for more details")
            
    except KeyboardInterrupt:
        print("\n🛑 Testing stopped by user")
    except Exception as e:
        print(f"\n❌ Testing failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
