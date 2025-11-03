import google.generativeai as genai
import os

# --- 1. Configuration ---
# It's crucial to set your API key in your terminal first:
# export GEMINI_API_KEY="YOUR_API_KEY_HERE"
#
API_KEY = os.environ.get("GEMINI_API_KEY")

if not API_KEY:
    print("="*50)
    print("🚨 ERROR: GEMINI_API_KEY environment variable not set.")
    print("Please set it before running:")
    print("export GEMINI_API_KEY=\"YOUR_KEY_HERE\"")
    print("="*50)
    exit()

try:
    genai.configure(api_key=API_KEY)
    print("✅ Successfully configured Gemini API.")
except Exception as e:
    print(f"🚨 ERROR: Could not configure Gemini API. Is your key valid? {e}")
    exit()

# --- 2. List Models ---
print("\n--- Finding all models that support 'generateContent' ---")
count = 0
for model in genai.list_models():
    # We only care about models that can be used by our server
    if 'generateContent' in model.supported_generation_methods:
        print(f"✅ {model.name}")
        count += 1

print("---------------------------------------------------------")
print(f"Found {count} usable models.")
print("\nCopy one of the 'gemini-...' model names from the list above and paste it into your 'llm_server_gemini.py' file.")
