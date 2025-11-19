#!/usr/bin/env python3
"""
Test script to verify the ContentManager and vector database fixes
"""

import os
import sys
import logging

# Set up basic logging
logging.basicConfig(level=logging.INFO)

def test_content_manager():
    """Test ContentManager initialization"""
    try:
        from services.content_manager import ContentManager
        
        print("✓ ContentManager import successful")
        
        # Test initialization
        cm = ContentManager()
        print("✓ ContentManager initialization successful")
        
        # Test file_metadata attribute
        if hasattr(cm, 'file_metadata'):
            print("✓ file_metadata attribute exists")
        else:
            print("✗ file_metadata attribute missing")
            return False
            
        # Test health check
        health = cm.health_check()
        print(f"✓ Health check: {health}")
        
        return True
        
    except Exception as e:
        print(f"✗ ContentManager test failed: {e}")
        return False

def test_vector_db():
    """Test VectorDB initialization"""
    try:
        from services.vector_db import VectorDBService
        
        print("✓ VectorDBService import successful")
        
        # Test initialization
        vdb = VectorDBService()
        print("✓ VectorDBService initialization successful")
        
        return True
        
    except Exception as e:
        print(f"✗ VectorDBService test failed: {e}")
        return False

def test_azure_config():
    """Test Azure configuration"""
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        required_vars = ['AZURE_ENDPOINT', 'AZURE_API_KEY', 'AZURE_MODEL_NAME']
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"✗ Missing Azure config vars: {missing_vars}")
            return False
        else:
            print("✓ Azure configuration variables present")
            return True
            
    except Exception as e:
        print(f"✗ Azure config test failed: {e}")
        return False

if __name__ == "__main__":
    print("Testing fixes...")
    print("=" * 50)
    
    tests = [
        ("ContentManager", test_content_manager),
        ("VectorDB", test_vector_db),
        ("Azure Config", test_azure_config)
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\nTesting {test_name}:")
        result = test_func()
        results.append((test_name, result))
    
    print("\n" + "=" * 50)
    print("Test Results:")
    for test_name, result in results:
        status = "PASS" if result else "FAIL"
        print(f"{test_name}: {status}")
    
    all_passed = all(result for _, result in results)
    if all_passed:
        print("\n🎉 All tests passed! You can now try running the app.")
    else:
        print("\n❌ Some tests failed. Check the errors above.")
    
    sys.exit(0 if all_passed else 1)