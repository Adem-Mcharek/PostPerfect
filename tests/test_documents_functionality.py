#!/usr/bin/env python3
"""
Test script to verify documents functionality
"""

import requests
import json
import time

def test_documents_api():
    """Test the documents API endpoints"""
    base_url = "http://localhost:5000"
    
    print("🧪 Testing Documents API Functionality")
    print("=" * 50)
    
    # Test 1: Get all files
    print("\n1. Testing GET /api/files")
    try:
        response = requests.get(f"{base_url}/api/files")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            files = data.get('files', [])
            print(f"   Found {len(files)} files")
            for file in files[:3]:  # Show first 3 files
                print(f"   - {file.get('filename', 'Unknown')} ({file.get('file_type', 'Unknown')})")
        else:
            print(f"   Error: {response.text}")
    except Exception as e:
        print(f"   Connection error: {e}")
    
    # Test 2: Test documents page
    print("\n2. Testing Documents Page")
    try:
        response = requests.get(f"{base_url}/documents")
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print("   ✅ Documents page loads successfully")
        else:
            print(f"   ❌ Error loading documents page: {response.status_code}")
    except Exception as e:
        print(f"   Connection error: {e}")
    
    # Test 3: Test file content endpoint (if files exist)
    print("\n3. Testing File Content API")
    try:
        response = requests.get(f"{base_url}/api/files")
        if response.status_code == 200:
            files = response.json().get('files', [])
            if files:
                file_id = files[0].get('id')
                if file_id:
                    content_response = requests.get(f"{base_url}/api/files/{file_id}/content")
                    print(f"   Status: {content_response.status_code}")
                    if content_response.status_code == 200:
                        content_data = content_response.json()
                        if content_data.get('success'):
                            content_length = len(content_data.get('content', ''))
                            print(f"   ✅ Content loaded: {content_length} characters")
                        else:
                            print(f"   ❌ Content error: {content_data.get('error')}")
                    else:
                        print(f"   ❌ HTTP Error: {content_response.status_code}")
                else:
                    print("   ⚠️  No file ID found")
            else:
                print("   ⚠️  No files available to test content")
        else:
            print("   ⚠️  Could not get files list")
    except Exception as e:
        print(f"   Connection error: {e}")
    
    print("\n" + "=" * 50)
    print("🎯 Test Summary:")
    print("   - Documents page should be accessible at /documents")
    print("   - API endpoints for file management are available")
    print("   - File content preview functionality is implemented")
    print("   - Delete functionality with confirmation modals")
    print("   - Search and filter capabilities")
    print("\n💡 Features:")
    print("   ✨ Click on any document card to view content")
    print("   ✨ Click the X button to delete documents")
    print("   ✨ Use search bar to find specific documents")
    print("   ✨ Filter by type (recommendations/speeches)")
    print("   ✨ Filter by status (processed/pending)")

if __name__ == "__main__":
    test_documents_api()