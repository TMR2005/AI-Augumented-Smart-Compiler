import sys
import os
import requests
from dotenv import load_dotenv

# --- Load API Key ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-preview-09-2025:generateContent?key={API_KEY}"
if not API_KEY:
    print("Error: API_KEY not found in .env file.", file=sys.stderr)
    sys.exit(1)

# --- Define the System Prompt for the Validator Agent ---
validator_system_prompt = """
You are an expert compiler verifier. Your task is to determine if two versions of a Three-Address Code (TAC) program are semantically equivalent.
"Semantically equivalent" means they must produce the exact same output for all possible inputs.

You will be given an "Original" program and an "Optimized" program.
You must analyze them and respond with a single word:
-   Respond with "VALID" if they are semantically equivalent.
-   Respond with "INVALID" if the optimization has changed the program's logic.

Do NOT provide any explanation, JSON, or conversational text. Just the single word.
"""

# --- Main function to call the Gemini API ---
def validate_code(original_tac: str, optimized_tac: str) -> str:
    """
    Asks the LLM to validate the semantic equivalence of two TAC sequences.
    """
    if not API_KEY:
        return "INVALID (GEMINI_API_KEY not found)"

    user_query = f"""
Original:
---
{original_tac}
---

Optimized:
---
{optimized_tac}
---

Are these two programs semantically equivalent? Respond with only the word "VALID" or "INVALID".
"""

    payload = {
        "contents": [{"parts": [{"text": user_query}]}],
        "systemInstruction": {"parts": [{"text": validator_system_prompt}]}
    }

    try:
        response = requests.post(API_URL, json=payload)
        response.raise_for_status()
        result_json = response.json()
        
        response_text = result_json.get("candidates", [{}])[0] \
                                   .get("content", {}) \
                                   .get("parts", [{}])[0] \
                                   .get("text", "INVALID (AI response was empty)").strip()

        # Clean up the response to be safe
        if "VALID" in response_text:
            return "VALID"
        else:
            return "INVALID"

    except Exception as e:
        print(f"Gemini API call failed: {e}", file=sys.stderr)
        return "INVALID (AI generation error)"

# --- Script entry point ---
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python llm_validator.py \"<original_code>\" \"<optimized_code>\"", file=sys.stderr)
        sys.exit(1)
        
    original_code = sys.argv[1]
    optimized_code = sys.argv[2]
    
    # Get the validation result from the agent
    result = validate_code(original_code, optimized_code)
    
    # Print ONLY the final result to standard output
    print(result, end="")