import os
from google import genai
from google.genai import errors
from dotenv import load_dotenv

# 1. Load your credentials
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

def check_gemini_key():
    if not API_KEY:
        print("❌ Error: No API Key found. Check your .env file.")
        return

    # 2. Initialize the Client
    client = genai.Client(api_key=API_KEY)

    try:
        # 3. Attempt a simple operation (listing models)
        print("🔄 Validating API Key...")
        models = client.models.list()
        
        # If the above line doesn't crash, the key is working
        print("✅ Success! Your API key is working.")
        print("Available Models Sample:")
        for model in list(models)[:3]: # Show first 3
            print(f" - {model.name}")

    except errors.ClientError as e:
        print(f"❌ API Key Invalid or Unauthorized: {e}")
    except Exception as e:
        print(f"⚠️ An unexpected error occurred: {e}")

if __name__ == "__main__":
    check_gemini_key()