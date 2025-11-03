import sys
import os
import json
import requests
from dotenv import load_dotenv

# --- Load API Key ---
load_dotenv()
API_KEY = os.getenv("API_KEY")
API_URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash-preview-09-2025:generateContent?key={API_KEY}"

# --- Define the System Prompt for the Optimizer Agent ---
optimizer_system_prompt = """
You are an expert compiler optimization engineer. Your task is to optimize a given sequence of Three-Address Code (TAC) from a language called 'Mini C'.

You must apply **only** the following **local peephole optimizations** where possible:
1.  **Constant Folding:** Evaluate constant expressions.
    * *Example:* `t1 = 5 + 3` becomes `t1 = 8`.
2.  **Constant Propagation:** Replace a variable with its known constant value.
    * *Example:* `t1 = 10` followed by `t2 = t1 + 5` becomes `t1 = 10` and `t2 = 10 + 5`.
3.  **Copy Propagation:** Replace a variable with the variable it was copied from.
    * *Example:* `t1 = a` followed by `t2 = t1 + 5` becomes `t1 = a` and `t2 = a + 5`.
4.  **Strength Reduction:** Replace expensive operations (like `* 2` or `/ 2`) with cheaper bitwise shifts.
    * *Example:* `t1 = a * 2` becomes `t1 = a << 1`.
5.  **Local Dead Code Elimination:** After propagation, if a temporary variable's assignment is no longer used, remove it.
    * *Example:* `t1 = a; t2 = a + 5;` becomes `t2 = a + 5;` (if `t1` is not used again).

**IMPORTANT RULES:**
* **DO NOT** remove labels (`L0:`, `L1:`).
* **DO NOT** remove `GOTO` or `IFZ` statements.
* **DO NOT** perform loop, DAG, or any other global analysis. Stick to the 5 rules above.
* **DO NOT** change the logic. The final output must be semantically equivalent.

Your response **MUST** be a single, minified JSON object matching the provided schema.
If you cannot optimize the code, return the original code and set "success" to false.
"""

# --- Define the JSON schema Gemini must return ---
optimizer_schema = {
    "type": "OBJECT",
    "properties": {
        "optimized_code": {
            "type": "STRING",
            "description": "The final, optimized TAC. Newlines must be escaped as \\n."
        },
        "optimizations_applied": {
            "type": "ARRAY",
            "items": { "type": "STRING" }
        },
        "success": { "type": "BOOLEAN" },
        "error_reason": { "type": "STRING" }
    },
    "required": ["optimized_code", "optimizations_applied", "success"]
}

# --- Main function to call the Gemini API ---
def get_optimized_ir(tac_chunk: str) -> dict:
    """
    Generates a structured, optimized IR from the Gemini API.
    """
    if not API_KEY:
        return {
            "optimized_code": tac_chunk,
            "success": False,
            "error_reason": "GEMINI_API_KEY not found in .env file"
        }

    payload = {
        "contents": [{
            "parts": [{"text": tac_chunk}]
        }],
        "systemInstruction": {
            "parts": [{"text": optimizer_system_prompt}]
        },
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": optimizer_schema
        }
    }

    try:
        response = requests.post(API_URL, json=payload)
        response.raise_for_status() # Raise an exception for bad status codes
        
        result_json = response.json()
        
        # Extract the JSON text from the API response
        optimized_json_text = result_json.get("candidates", [{}])[0] \
                                         .get("content", {}) \
                                         .get("parts", [{}])[0] \
                                         .get("text", "{}")
        
        # Parse the JSON string provided by the model
        parsed_data = json.loads(optimized_json_text)
        return parsed_data

    except Exception as e:
        print(f"Gemini API call failed: {e}", file=sys.stderr)
        return {
            "optimized_code": tac_chunk,
            "success": False,
            "error_reason": f"API call failed: {e}"
        }

# --- Script entry point ---
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python llm_optimizer.py \"<tac_code>\"", file=sys.stderr)
        sys.exit(1)
        
    unoptimized_tac = sys.argv[1]
    
    # Get the structured response from the agent
    result = get_optimized_ir(unoptimized_tac)
    
    # Print ONLY the final code to standard output
    # This replaces \n with actual newlines for the C program's output
    print(result.get("optimized_code", unoptimized_tac).replace("\\n", "\n"), end="")