#!/usr/bin/env python3
"""
Test script to verify file upload functionality
"""

import os
import tempfile
from services.content_manager import ContentManager
from werkzeug.datastructures import FileStorage
import io

def test_upload_functionality():
    """Test file upload functionality"""
    try:
        # Initialize ContentManager
        cm = ContentManager()
        print("✓ ContentManager initialized")
        
        # Create a test file
        test_content = "This is a test document for LinkedIn post generation.\n\nIt contains some sample content that can be used for RAG operations."
        
        # Create a file-like object
        file_obj = io.BytesIO(test_content.encode('utf-8'))
        file_storage = FileStorage(
            stream=file_obj,
            filename="test_document.txt",
            content_type="text/plain"
        )
        
        print("✓ Test file created")
        
        # Test upload
        result = cm.upload_file(file_storage, 'recommendation', 'Test document for upload')
        
        if result.get('success'):
            print(f"✓ File upload successful: {result.get('filename')}")
            print(f"  File ID: {result.get('file_id')}")
            print(f"  Processed: {result.get('processed')}")
            
            # Test get_recent_files
            recent_files = cm.get_recent_files()
            print(f"✓ Recent files retrieved: {len(recent_files)} files")
            
            # Test get_context_sources
            sources = cm.get_context_sources()
            print(f"✓ Context sources retrieved: {len(sources)} sources")
            
            # Test get_storage_stats
            stats = cm.get_storage_stats()
            print(f"✓ Storage stats retrieved: {stats.get('total_files', 0)} total files")
            
            return True
        else:
            print(f"✗ File upload failed: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"✗ Upload test failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing file upload functionality...")
    print("=" * 50)
    
    success = test_upload_functionality()
    
    print("\n" + "=" * 50)
    if success:
        print("🎉 Upload functionality test passed!")
    else:
        print("❌ Upload functionality test failed!")