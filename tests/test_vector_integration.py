#!/usr/bin/env python3
"""
Test script to debug vector database integration issues
"""
import sys
import os
sys.path.append('.')

from services.content_manager import ContentManager
from services.vector_db import VectorDBService
from io import BytesIO
from werkzeug.datastructures import FileStorage

def test_file_upload():
    """Test the complete file upload and vector storage pipeline"""
    
    print("=== Testing Vector Database Integration ===")
    
    # Create a simple test file
    test_content = """
This is a test document for LinkedIn post generation.
It contains multiple sentences to test text chunking.
The content should be processed and stored in the vector database.
This will help us understand AI and machine learning applications.
"""
    
    # Create a file-like object
    test_file = FileStorage(
        stream=BytesIO(test_content.encode('utf-8')),
        filename="test_vector_integration.txt",
        content_type="text/plain"
    )
    
    # Initialize services
    print("Initializing ContentManager...")
    content_manager = ContentManager()
    
    print("Before upload - Vector DB stats:")
    vector_db = VectorDBService()
    stats_before = vector_db.get_collection_stats()
    print(f"  Documents: {stats_before.get('document_count', 0)}")
    
    # Upload the file
    print("\nUploading test file...")
    result = content_manager.upload_file(test_file, 'recommendation', 'Test file for vector integration')
    
    print(f"Upload result: {result}")
    
    if result.get('success'):
        file_id = result['file_id']
        
        # Check the metadata
        print(f"\nChecking file metadata for ID: {file_id}")
        file_info = content_manager.get_file(file_id)
        if file_info['success']:
            file_data = file_info['file']
            print(f"  Processed: {file_data.get('processed', False)}")
            print(f"  Vector IDs count: {len(file_data.get('vector_ids', []))}")
            print(f"  Vector IDs: {file_data.get('vector_ids', [])}")
        
        # Check vector database
        print("\nAfter upload - Vector DB stats:")
        stats_after = vector_db.get_collection_stats()
        print(f"  Documents: {stats_after.get('document_count', 0)}")
        print(f"  Documents added: {stats_after.get('document_count', 0) - stats_before.get('document_count', 0)}")
        
        # Test search
        print("\nTesting search in vector DB:")
        search_results = vector_db.similarity_search("test document", k=3)
        print(f"  Found {len(search_results)} results")
        for i, result in enumerate(search_results):
            if 'test_vector_integration.txt' in result.get('metadata', {}).get('source_file', ''):
                print(f"  Result {i+1}: Found our test document!")
                print(f"    ID: {result['id']}")
                print(f"    Content: {result['content'][:100]}...")
                break
        else:
            print("  Our test document not found in search results")
    
    print("\n=== Test Complete ===")

if __name__ == "__main__":
    test_file_upload()