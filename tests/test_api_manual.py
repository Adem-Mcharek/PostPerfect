#!/usr/bin/env python3
"""
Manual test script for API endpoints.
This script demonstrates the API functionality with real requests.
"""

import requests
import json
import time
from io import BytesIO

# Base URL for the API
BASE_URL = "http://localhost:5000/api"

def test_health_check():
    """Test the health check endpoint"""
    print("Testing health check endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_file_upload():
    """Test file upload endpoint"""
    print("\nTesting file upload endpoint...")
    try:
        # Create a sample file
        file_content = "This is a sample recommendation file for testing the API endpoints."
        files = {
            'file': ('test_recommendation.txt', BytesIO(file_content.encode()), 'text/plain')
        }
        data = {
            'file_type': 'recommendation',
            'description': 'Test file uploaded via API'
        }
        
        response = requests.post(f"{BASE_URL}/upload", files=files, data=data)
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            return response.json().get('file_id')
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_post_generation():
    """Test post generation endpoint"""
    print("\nTesting post generation endpoint...")
    try:
        data = {
            'query': 'How to improve team collaboration in remote work environments',
            'tone': 'professional',
            'length': 'medium',
            'include_hashtags': True,
            'include_cta': False
        }
        
        response = requests.post(f"{BASE_URL}/generate", 
                               json=data,
                               headers={'Content-Type': 'application/json'})
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        
        if response.status_code == 200:
            return response.json().get('id')
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None

def test_list_files():
    """Test list files endpoint"""
    print("\nTesting list files endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/files")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_list_posts():
    """Test list posts endpoint"""
    print("\nTesting list posts endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/posts")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_get_context_sources():
    """Test get context sources endpoint"""
    print("\nTesting context sources endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/context/sources")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_storage_stats():
    """Test storage statistics endpoint"""
    print("\nTesting storage statistics endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/files/stats")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    """Run all API tests"""
    print("=== LinkedIn Post Generator API Manual Tests ===\n")
    
    # Test health check
    if not test_health_check():
        print("Health check failed. Make sure the server is running.")
        return
    
    # Test file upload
    file_id = test_file_upload()
    
    # Test post generation
    post_id = test_post_generation()
    
    # Test listing endpoints
    test_list_files()
    test_list_posts()
    test_get_context_sources()
    test_storage_stats()
    
    print("\n=== API Tests Completed ===")
    print(f"File ID created: {file_id}")
    print(f"Post ID created: {post_id}")

if __name__ == "__main__":
    main()