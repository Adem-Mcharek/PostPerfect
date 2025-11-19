#!/usr/bin/env python3
"""
Test Azure OpenAI connection and model configuration
"""
import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add current directory to path
sys.path.append('.')

from integrations.azure_client import AzureAIClient
from config import Config

def test_azure_connection():
    """Test Azure OpenAI connection"""
    print("Testing Azure OpenAI connection...")
    
    # Initialize client
    client = AzureAIClient()
    
    # Test authentication
    print("Testing authentication...")
    if client.authenticate():
        print("✅ Authentication successful!")
    else:
        print("❌ Authentication failed!")
        return False
    
    # Test simple content generation
    print("Testing content generation...")
    try:
        response = client.generate_content_sync(
            prompt="Write a short professional LinkedIn post about the importance of AI in telecommunications.",
            max_tokens=200,
            temperature=0.7
        )
        
        if response.success:
            print("✅ Content generation successful!")
            print(f"Generated content:\n{response.content}")
            print(f"Model used: {response.model}")
            print(f"Usage: {response.usage}")
        else:
            print(f"❌ Content generation failed: {response.error_message}")
            return False
            
    except Exception as e:
        print(f"❌ Content generation error: {str(e)}")
        return False
    
    return True

def test_configuration():
    """Test configuration values"""
    print("Testing configuration...")
    
    config = Config()
    missing = config.validate_required_settings()
    
    if missing:
        print(f"❌ Missing configuration: {', '.join(missing)}")
        return False
    else:
        print("✅ All required configuration present!")
        print(f"Azure Endpoint: {config.AZURE_ENDPOINT}")
        print(f"Model Name: {config.AZURE_MODEL_NAME}")
        print(f"API Version: {config.AZURE_API_VERSION}")
        return True

if __name__ == "__main__":
    print("=== Azure OpenAI Configuration Test ===\n")
    
    # Test configuration
    config_ok = test_configuration()
    print()
    
    if config_ok:
        # Test connection
        connection_ok = test_azure_connection()
        print()
        
        if connection_ok:
            print("🎉 All tests passed! Your Azure OpenAI setup is working correctly.")
        else:
            print("❌ Connection tests failed. Please check your Azure configuration.")
    else:
        print("❌ Configuration tests failed. Please check your environment variables.")