import sys
import os
import requests
from dotenv import load_dotenv

# --- Load API Key ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-preview-09-2025:generateContent?key={API_KEY}"

# --- Define the System Prompt for the Spiller Agent ---
spiller_system_prompt = """
You are an expert MIPS register allocation assistant.
Your task is to decide which temporary register to "spill" (evict) to make room for a new value.

You will be given the current state of the 8 temporary registers ($t0-$t7) and a list of the *next* 10-15 instructions.
Analyze the upcoming instructions to see which register holds a variable that is used *furthest in the future*, or *not at all*. This is the ideal register to spill.

RULES:
- Respond with ONLY the register name to spill (e.g., "$t3").
- Do NOT provide any explanation, JSON, or conversational text.
- If multiple registers are good candidates, just pick one.
"""

# --- Main function to call the Gemini API ---
def get_spill_decision(register_map: str, upcoming_tac: str) -> str:
    """
    Asks the LLM to decide which register to spill.
    """
    fallback_register = "$t0" # Default spill register on any failure

    if not API_KEY:
        print("GEMINI_API_KEY not found, using fallback.", file=sys.stderr)
        return fallback_register

    user_query = f"""
Current Register Map:
{register_map}

Upcoming Instructions:
{upcoming_tac}

Task: Which register ($t0-$t7) is the best one to spill?
Respond with only the register name.
"""

    payload = {
        "contents": [{"parts": [{"text": user_query}]}],
        "systemInstruction": {"parts": [{"text": spiller_system_prompt}]}
    }

    try:
        response = requests.post(API_URL, json=payload)
        response.raise_for_status()
        result_json = response.json()

        response_text = result_json.get("candidates", [{}])[0] \
                                   .get("content", {}) \
                                   .get("parts", [{}])[0] \
                                   .get("text", fallback_register).strip()

        # Basic validation to ensure it's a register
        if response_text.startswith("$t") and len(response_text) == 3 and response_text[2].isdigit():
            return response_text
        else:
            print(f"AI response '{response_text}' was not a valid register. Using fallback.", file=sys.stderr)
            return fallback_register

    except Exception as e:
        print(f"Gemini API call failed: {e}", file=sys.stderr)
        return fallback_register

# --- Script entry point ---
if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python llm_spiller.py \"<register_map>\" \"<upcoming_tac>\"", file=sys.stderr)
        sys.exit(1)
        
    register_map_str = sys.argv[1]
    upcoming_tac_str = sys.argv[2]
    
    # Get the validation result from the agent
    result = get_spill_decision(register_map_str, upcoming_tac_str)
    
    # Print ONLY the final result to standard output
    print(result, end="")