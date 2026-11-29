#!/usr/bin/env python3
"""
Test script for StudyBuddy Backend Endpoints
Tests the key endpoints to ensure they're working
"""

import requests
import json
import time

def test_backend_endpoints():
    """Test the main backend endpoints."""
    
    base_url = "http://localhost:8000"
    
    print("🧪 Testing StudyBuddy Backend Endpoints")
    print("=" * 60)
    
    # Test 1: Health Check
    print("\n1️⃣ Testing Health Check...")
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        if response.status_code == 200:
            health_data = response.json()
            print(f"✅ Health Check: {health_data.get('status', 'Unknown')}")
            if 'services' in health_data:
                print("   Services Status:")
                for service, status in health_data['services'].items():
                    print(f"   - {service}: {status}")
        else:
            print(f"❌ Health Check failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Health Check error: {e}")
    
    # Test 2: Test Endpoint
    print("\n2️⃣ Testing Test Endpoint...")
    try:
        response = requests.get(f"{base_url}/test", timeout=10)
        if response.status_code == 200:
            test_data = response.json()
            print(f"✅ Test Endpoint: {test_data.get('status', 'Unknown')}")
            if 'services' in test_data:
                print("   Services Status:")
                for service, status in test_data['services'].items():
                    print(f"   - {service}: {status}")
        else:
            print(f"❌ Test Endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Test Endpoint error: {e}")
    
    # Test 3: Root Endpoint
    print("\n3️⃣ Testing Root Endpoint...")
    try:
        response = requests.get(f"{base_url}/", timeout=10)
        if response.status_code == 200:
            root_data = response.json()
            print(f"✅ Root Endpoint: {root_data.get('message', 'Unknown')}")
            print(f"   Version: {root_data.get('version', 'Unknown')}")
        else:
            print(f"❌ Root Endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Root Endpoint error: {e}")
    
    # Test 4: Documents Endpoint (with test user)
    print("\n4️⃣ Testing Documents Endpoint...")
    test_user_id = "test_user_123"
    try:
        response = requests.get(f"{base_url}/users/{test_user_id}/documents", timeout=10)
        if response.status_code == 200:
            docs_data = response.json()
            print(f"✅ Documents Endpoint: {docs_data.get('message', 'Unknown')}")
            print(f"   Total Documents: {docs_data.get('total_documents', 0)}")
        elif response.status_code == 503:
            print("⚠️ Documents Endpoint: Service temporarily unavailable (managers not initialized)")
        else:
            print(f"❌ Documents Endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Documents Endpoint error: {e}")
    
    # Test 5: Stats Endpoint
    print("\n5️⃣ Testing Stats Endpoint...")
    try:
        response = requests.get(f"{base_url}/users/{test_user_id}/stats", timeout=10)
        if response.status_code == 200:
            stats_data = response.json()
            print(f"✅ Stats Endpoint: {stats_data.get('message', 'Unknown')}")
            print(f"   Total Documents: {stats_data.get('total_documents', 0)}")
            print(f"   Total Chunks: {stats_data.get('total_chunks', 0)}")
        elif response.status_code == 503:
            print("⚠️ Stats Endpoint: Service temporarily unavailable (managers not initialized)")
        else:
            print(f"❌ Stats Endpoint failed: {response.status_code}")
    except Exception as e:
        print(f"❌ Stats Endpoint error: {e}")
    
    print("\n🎯 Backend Endpoint Testing Complete!")
    print("=" * 60)
    
    # Summary
    print("\n📊 Summary:")
    print("- If you see ✅, the endpoint is working")
    print("- If you see ⚠️, the service is running but managers aren't initialized")
    print("- If you see ❌, there's a connection or server issue")
    
    print(f"\n🌐 Backend URL: {base_url}")
    print(f"📚 API Docs: {base_url}/docs")
    print(f"🏥 Health: {base_url}/health")

if __name__ == "__main__":
    print("🚀 Starting Backend Endpoint Tests...")
    print("Make sure your backend is running on http://localhost:8000")
    print("=" * 60)
    
    try:
        test_backend_endpoints()
    except KeyboardInterrupt:
        print("\n🛑 Testing stopped by user")
    except Exception as e:
        print(f"\n❌ Testing failed: {e}")
        import traceback
        traceback.print_exc()
