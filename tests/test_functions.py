#!/usr/bin/env python3
"""
Test script for linkedin_ai_functions.py
Run this to verify everything is working correctly
"""

def test_functions():
    """Test all major functions"""
    print("🧪 Testing LinkedIn AI Functions...")
    print("="*50)
    
    try:
        # Import the functions
        from linkedin_ai_functions import *
        print("✅ Functions imported successfully")
        
        # Test connection
        print("\n🔗 Testing Azure OpenAI connection...")
        if quick_test():
            print("✅ Connection test passed")
        else:
            print("❌ Connection test failed - check your .env file")
            return False
        
        # Test quick generation
        print("\n📝 Testing content generation...")
        test_content = "AI is revolutionizing the workplace with new tools and capabilities."
        result = quick_generate(test_content, style="professional")
        
        if result:
            print("✅ Content generation successful")
            print(f"Sample output: {result[:100]}...")
        else:
            print("❌ Content generation failed")
            return False
        
        # Test data loading (if files exist)
        print("\n📊 Testing data loading...")
        try:
            df = quick_load_and_preview("./output")
            if not df.empty:
                print("✅ Data loading successful")
            else:
                print("ℹ️  No scraped data found (this is okay - run your scraper first)")
        except Exception as e:
            print(f"ℹ️  Data loading test skipped: {e}")
        
        print("\n🎉 All core functions are working!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure linkedin_ai_functions.py is in the same directory")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_functions()
    if success:
        print("\n✅ Everything is ready! You can now use the functions in your notebook.")
        print("💡 Next steps:")
        print("   1. Open prompt.ipynb")
        print("   2. Run the cells to see examples")
        print("   3. Use the functions to generate your LinkedIn content!")
    else:
        print("\n❌ Setup incomplete. Please fix the issues above.")

