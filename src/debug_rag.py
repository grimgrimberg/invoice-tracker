import os
from dotenv import load_dotenv

print("="*60)
print("RAG SERVICE DEBUGGING")
print("="*60)

# Check .env file
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
print(f"1. .env file path: {env_path}")
print(f"2. .env file exists: {os.path.exists(env_path)}")

if os.path.exists(env_path):
    with open(env_path, 'r') as f:
        content = f.read()
    print(f"3. .env file content preview: {content[:100]}...")

# Load environment
load_dotenv(env_path)
api_key = os.getenv('GEMINI_API_KEY')
print(f"4. API key found: {'Yes' if api_key else 'No'}")
print(f"5. API key length: {len(api_key) if api_key else 0}")

# Test google-generativeai import
try:
    import google.generativeai as genai
    print("6. ✅ google-generativeai imported successfully")
except ImportError as e:
    print(f"6. ❌ google-generativeai import failed: {e}")
    print("   Install with: pip install google-generativeai")

# Test RAG service
if api_key:
    try:
        from services.rag_service import InvoiceRAGService
        rag = InvoiceRAGService()
        print("7. ✅ RAG service initialized successfully!")
    except Exception as e:
        print(f"7. ❌ RAG service failed: {e}")
        import traceback
        traceback.print_exc()
else:
    print("7. ❌ Cannot test RAG service - no API key")

print("="*60)