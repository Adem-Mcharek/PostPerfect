#!/usr/bin/env python3
"""
Test script to verify Azure AI integration for post generation
"""

import os
from services.post_generator import PostGenerator
from integrations.azure_client import AzureAIClient
from config import Config

def test_azure_configuration():
    """Test Azure configuration and authentication"""
    print("🔧 Testing Azure Configuration")
    print("=" * 50)
    
    try:
        # Load configuration
        config = Config()
        
        print("1. Checking environment variables...")
        required_vars = ['AZURE_ENDPOINT', 'AZURE_API_KEY', 'AZURE_MODEL_NAME']
        missing_vars = []
        
        for var in required_vars:
            value = getattr(config, var, None)
            if value:
                print(f"   ✅ {var}: {value[:20]}..." if len(str(value)) > 20 else f"   ✅ {var}: {value}")
            else:
                print(f"   ❌ {var}: Not set")
                missing_vars.append(var)
        
        if missing_vars:
            print(f"\n❌ Missing required variables: {missing_vars}")
            return False
        
        print("\n2. Testing Azure client initialization...")
        azure_client = AzureAIClient(config)
        
        print("3. Testing authentication...")
        auth_success = azure_client.authenticate()
        
        if auth_success:
            print("   ✅ Azure authentication successful")
            return True
        else:
            print("   ❌ Azure authentication failed")
            return False
            
    except Exception as e:
        print(f"❌ Azure configuration test failed: {e}")
        return False

def test_post_generation():
    """Test post generation with Azure AI"""
    print("\n🎯 Testing Post Generation")
    print("=" * 50)
    
    try:
        # Initialize post generator
        post_generator = PostGenerator()
        
        # Test scenarios
        test_cases = [
            {
                'query': 'artificial intelligence in healthcare',
                'tone': 'professional',
                'length': 'medium',
                'include_hashtags': True,
                'include_cta': True
            },
            {
                'query': 'digital transformation leadership',
                'tone': 'informative',
                'length': 'short',
                'include_hashtags': True,
                'include_cta': False
            }
        ]
        
        successful_generations = 0
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n📝 Test Case {i}: {test_case['query']}")
            
            result = post_generator.generate_post(**test_case)
            
            if result.get('success'):
                print("   ✅ Generation successful")
                print(f"   📄 Content preview: {result.get('generated_content', '')[:100]}...")
                print(f"   🔧 Method: {result.get('generation_method', 'unknown')}")
                successful_generations += 1
            else:
                print(f"   ❌ Generation failed: {result.get('error', 'Unknown error')}")
        
        print(f"\n📊 Results: {successful_generations}/{len(test_cases)} successful")
        return successful_generations > 0
        
    except Exception as e:
        print(f"❌ Post generation test failed: {e}")
        return False

def test_fallback_generation():
    """Test fallback generation when Azure is not available"""
    print("\n🔄 Testing Fallback Generation")
    print("=" * 50)
    
    try:
        # Create a post generator with a mock Azure client that will fail
        post_generator = PostGenerator()
        
        # Force Azure to fail by using invalid credentials temporarily
        original_key = post_generator.azure_client.config.AZURE_API_KEY
        post_generator.azure_client.config.AZURE_API_KEY = "invalid_key"
        post_generator.azure_client._authenticated = False
        
        # Test fallback generation
        result = post_generator.generate_post(
            query="technology innovation",
            tone="casual",
            length="medium",
            include_hashtags=True,
            include_cta=True
        )
        
        # Restore original key
        post_generator.azure_client.config.AZURE_API_KEY = original_key
        
        if result.get('success'):
            print("   ✅ Fallback generation successful")
            print(f"   📄 Content: {result.get('generated_content', '')[:200]}...")
            print(f"   🔧 Method: {result.get('generation_method', 'unknown')}")
            return True
        else:
            print(f"   ❌ Fallback generation failed: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"❌ Fallback generation test failed: {e}")
        return False

def test_rag_integration():
    """Test RAG integration with post generation"""
    print("\n🔍 Testing RAG Integration")
    print("=" * 50)
    
    try:
        post_generator = PostGenerator()
        
        # Test with a query that should find relevant content
        result = post_generator.generate_post(
            query="artificial intelligence healthcare",
            tone="professional",
            length="medium",
            include_hashtags=True,
            include_cta=True
        )
        
        if result.get('success'):
            rag_sources = result.get('rag_sources', [])
            print(f"   ✅ RAG integration working")
            print(f"   📚 Sources found: {len(rag_sources)}")
            for source in rag_sources:
                print(f"      - {source}")
            
            if rag_sources:
                print("   ✅ RAG context successfully retrieved")
            else:
                print("   ⚠️  No RAG sources found (may be expected if no documents uploaded)")
            
            return True
        else:
            print(f"   ❌ RAG integration test failed: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"❌ RAG integration test failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Azure AI Post Generation Tests")
    print("=" * 80)
    
    # Run tests
    tests = [
        ("Azure Configuration", test_azure_configuration),
        ("Post Generation", test_post_generation),
        ("Fallback Generation", test_fallback_generation),
        ("RAG Integration", test_rag_integration)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 Test Results Summary:")
    
    passed = 0
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"   {test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{len(results)} tests passed")
    
    if passed == len(results):
        print("\n🎉 All tests passed! Azure AI integration is working correctly.")
    elif passed > 0:
        print(f"\n⚠️  {passed} tests passed, {len(results)-passed} failed. Check the failures above.")
    else:
        print("\n❌ All tests failed. Check your Azure configuration and network connection.")