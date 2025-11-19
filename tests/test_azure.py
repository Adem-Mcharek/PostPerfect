"""
Test Azure OpenAI connection
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

print("=" * 60)
print("AZURE CONNECTION TEST")
print("=" * 60)

# Check environment variables
azure_endpoint = os.getenv('AZURE_ENDPOINT')
azure_api_key = os.getenv('AZURE_API_KEY')
azure_model_name = os.getenv('AZURE_MODEL_NAME')
azure_api_version = os.getenv('AZURE_API_VERSION', '2024-02-01')

print("\n📋 Configuration Check:")
print(f"✓ AZURE_ENDPOINT: {'✅' if azure_endpoint else '❌'} {azure_endpoint[:50] if azure_endpoint else 'NOT SET'}")
print(f"✓ AZURE_API_KEY: {'✅' if azure_api_key else '❌'} {'***' + azure_api_key[-4:] if azure_api_key else 'NOT SET'}")
print(f"✓ AZURE_MODEL_NAME: {'✅' if azure_model_name else '❌'} {azure_model_name if azure_model_name else 'NOT SET'}")
print(f"✓ AZURE_API_VERSION: {azure_api_version}")

if not all([azure_endpoint, azure_api_key, azure_model_name]):
    print("\n❌ Missing required Azure credentials!")
    print("\nPlease set these environment variables in .env:")
    print("  AZURE_ENDPOINT=your_endpoint")
    print("  AZURE_API_KEY=your_key")
    print("  AZURE_MODEL_NAME=gpt-4 or gpt-35-turbo")
    exit(1)

# Try to import OpenAI
try:
    from openai import AzureOpenAI
    print("\n✅ OpenAI library imported successfully")
except Exception as e:
    print(f"\n❌ Failed to import OpenAI: {e}")
    exit(1)

# Try to create client
try:
    print("\n🔄 Creating Azure OpenAI client...")
    import httpx
    
    # Create custom HTTP client without proxies parameter
    http_client = httpx.Client()
    
    client = AzureOpenAI(
        api_version=azure_api_version,
        azure_endpoint=azure_endpoint,
        api_key=azure_api_key,
        http_client=http_client
    )
    print("✅ Azure OpenAI client created successfully!")
except Exception as e:
    print(f"❌ Failed to create client: {e}")
    print(f"   Error type: {type(e).__name__}")
    
    # Try alternative method without http_client
    try:
        print("\n🔄 Trying alternative connection method...")
        client = AzureOpenAI(
            api_version=azure_api_version,
            azure_endpoint=azure_endpoint,
            api_key=azure_api_key
        )
        print("✅ Azure OpenAI client created with alternative method!")
    except Exception as e2:
        print(f"❌ Alternative method also failed: {e2}")
        exit(1)

# Try to make a test request
try:
    print("\n🔄 Testing API connection with a simple request...")
    response = client.chat.completions.create(
        model=azure_model_name,
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Say 'Hello from Azure OpenAI!'"}
        ],
        max_tokens=50,
        temperature=0.7
    )
    
    if response and response.choices:
        print("✅ API request successful!")
        print(f"\n📝 Response: {response.choices[0].message.content}")
        print(f"📊 Tokens used: {response.usage.completion_tokens + response.usage.prompt_tokens}")
    else:
        print("❌ Empty response from API")
        exit(1)
        
except Exception as e:
    print(f"❌ API request failed: {e}")
    print(f"   Error type: {type(e).__name__}")
    exit(1)

print("\n" + "=" * 60)
print("✅ ALL TESTS PASSED - Azure connection is working!")
print("=" * 60)

