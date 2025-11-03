import sys
import os
import requests
from dotenv import load_dotenv

# --- Load API Key ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-preview-09-2025:generateContent?key={API_KEY}"

# --- Define the System Prompt for the Error Analyzer Agent ---
error_analyzer_prompt = """
You are an expert, friendly C compiler assistant. You will be given an error from a compiler for a simple language called 'Mini C'.
Your task is to provide a short, direct, and human-readable explanation of the error.

**About 'Mini C' Language:**
- It's a very simple C-like language.
- All statements MUST end with a semicolon (`;`).
- It supports `int` variables, `if/else` blocks, and a `print()` function.
- Code blocks use curly braces (`{}`).

**Your Task:**
1.  You will receive a line number, a generic error (like "syntax error"), and the token the parser failed on.
2.  Analyze this information to determine the *exact* problem.
3.  State the problem directly and confidently. Do NOT say "it's likely" or "you might have...". Be affirmative.
4.  Keep the explanation to 1-2 sentences.
5.  Do NOT use JSON or any other special formatting. Just provide the plain text explanation.

**Example:**
-   **Input:** "Error at line 5: syntax error. The parser failed near the token '}'."
-   **Your Output:** "Error on line 5: You missed a semicolon (;) on the line just before the closing brace '}'."
"""

# --- Main function to call the Gemini API ---
def get_error_explanation(line_num: str, error_msg: str, token: str) -> str:
    """
    Generates a human-friendly error explanation from the Gemini API.
    """
    if not API_KEY:
        return "Error: GEMINI_API_KEY not found in .env file."

    user_query = f"Explain this error: Error at line {line_num}: {error_msg}. The parser failed near the token '{token}'."

    payload = {
        "contents": [{"parts": [{"text": user_query}]}],
        "systemInstruction": {"parts": [{"text": error_analyzer_prompt}]}
    }

    try:
        response = requests.post(API_URL, json=payload)
        response.raise_for_status()
        result_json = response.json()
        
        explanation = result_json.get("candidates", [{}])[0] \
                                 .get("content", {}) \
                                 .get("parts", [{}])[0] \
                                 .get("text", "Error: AI response was empty.")
        return explanation

    except Exception as e:
        print(f"Gemini API call failed: {e}", file=sys.stderr)
        return "Error: AI model call failed."

# --- Script entry point ---
if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python llm_error_analyzer.py <line> \"<error>\" \"<token>\"", file=sys.stderr)
        sys.exit(1)
        
    line_number = sys.argv[1]
    error_message = sys.argv[2]
    unexpected_token = sys.argv[3]
    
    # Get the explanation from the agent
    result = get_error_explanation(line_number, error_message, unexpected_token)
    
    # Print ONLY the final explanation to standard output
    print(result, end="")