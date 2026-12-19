import os
import google.generativeai as genai
from flask import Flask, request, jsonify

if __package__:
    from .gemini_config import get_api_key
else:
    from gemini_config import get_api_key

API_KEY = get_api_key()
if not API_KEY:
    raise SystemExit("Set GEMINI_API_KEY in the environment or .env.local")
genai.configure(api_key=API_KEY)

# *** THIS IS THE NEW, SPECIALIZED PROMPT ***
# It tells the AI that the easy work is done and its ONLY job
# is to solve the register pressure problem.
if __package__:
    from .gemini_prompt import system_prompt, optimization_request
else:
    from gemini_prompt import system_prompt, optimization_request

ERROR_ANALYZER_PROMPT = """
You are an expert, friendly C compiler assistant for a language called 'Mini C'.
Your task is to provide a short, direct, and human-readable explanation of an error.
**About 'Mini C' Language:**
- All statements MUST end with a semicolon (`;`).
- It supports `int` variables, `if/else` blocks, and a `print()` function.
**Your Task:**
1. You will receive a line number, a generic error (like "syntax error"), and the token the parser failed on.
2. Analyze this information to determine the *exact* problem.
3. State the problem directly and confidently. Do NOT say "it's likely".
4. Keep the explanation to 1-2 sentences.
**Example Input:** {"line": 5, "error": "syntax error", "token": "}"}
**Your Output:** "Error on line 5: You missed a semicolon (;) on the line just before the closing brace '}'."
"""
# --- 2. Load Gemini Model (Global) ---
print("Initializing Gemini model...")
generation_config = {
  "temperature": 0.0, # 0.0 for maximum determinism
  "top_p": 1.0,
  "top_k": 1,
  "max_output_tokens": 8192,
}
safety_settings = [
  {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
  {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
  {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
  {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]
error_model = genai.GenerativeModel(
  model_name="models/gemini-2.5-pro", # Use a recent Flash model
  generation_config={"temperature": 0.1, "max_output_tokens": 1024},
  system_instruction=ERROR_ANALYZER_PROMPT
)
print("✅ Gemini model and error analyzer initialized.")

if __package__:
    from .verifier import check_equivalence
else:
    from verifier import check_equivalence

app = Flask(__name__)

@app.route("/optimize", methods=["POST"])
def optimize():
  unoptimized_tac = request.json.get("tac", "")
  if not unoptimized_tac:
    return jsonify({"error": "No 'tac' field in request"}), 400

  # 1. Build the prompt for Gemini
  try:
    instruction = system_prompt(request.json.get("registers", 8))
  except ValueError as error:
    return jsonify({"error": str(error)}), 400
  gemini_model = genai.GenerativeModel(
      model_name="models/gemini-flash-lite-latest",
      generation_config=generation_config,
      system_instruction=instruction,
      safety_settings=safety_settings,
  )
  prompt = optimization_request(unoptimized_tac)
  print("\n--- Calling Gemini API... ---")
  
  try:
    # 2. Call the Gemini API
    response = gemini_model.generate_content(prompt)
    
    # Check for a valid response BEFORE trying to access .text
    if not response.candidates or response.candidates[0].finish_reason.name != "STOP":
      finish_reason = response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN"
      print(f"🚨 ERROR: Gemini API call failed or was blocked. Finish Reason: {finish_reason}")
      
      # Check for specific safety blocking
      if finish_reason == "SAFETY":
        print("🚨 SAFETY BLOCK: The prompt or response was blocked by safety filters (false positive).")
      
      # Fallback to original code
      return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

    optimized_tac_raw = response.text
    print(f"--- RAW MODEL OUTPUT ---\n{optimized_tac_raw}\n------------------------")

  except Exception as e:
    print(f"🚨 ERROR calling Gemini API: {e}")
    return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

  # 3. Clean the output (remove comments, etc.)
  final_code_lines = []
  if optimized_tac_raw:
    for line in optimized_tac_raw.splitlines():
      stripped_line = line.strip()
      if not stripped_line:
        continue
      final_code_lines.append(stripped_line)
  
  optimized_tac_clean = "\n".join(final_code_lines)
  
  if not optimized_tac_clean:
    print("[Fallback] LLM returned no usable code instructions.")
    return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

  # 4. Verify the optimization
  is_safe = check_equivalence(unoptimized_tac, optimized_tac_clean)

  if is_safe:
    return jsonify({"optimized_tac": optimized_tac_clean, "verified": True})
  else:
    print("[Fallback] LLM optimization failed verification. Returning original code.")
    return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

# --- START OF FIX ---

@app.route("/analyze_error", methods=["POST"])
def analyze_error():
  data = request.json
  line = data.get("line")
  error = data.get("error")
  token = data.get("token")

  if line is None or error is None or token is None:
    return jsonify({"error": "Missing required fields"}), 400
  
  # Define the prompt for the robust try/except block
  prompt = f"Error on line {line}: {error} on token {token}"

  # DELETE the 3 lines that were here.
  # The try/except block is the correct logic.
  
  try:
    response = error_model.generate_content(prompt)

    if not response.candidates or response.candidates[0].finish_reason.name != "STOP":
      finish_reason = response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN"
      print(f"🚨 ERROR: Gemini API call failed. Finish Reason: {finish_reason}")
      return jsonify({"explanation": "AI analysis failed. Please check the server logs."})

    explanation = response.text.strip()
    print(f"--- AI Explanation ---\n{explanation}\n------------------------")
    # Return using the "explanation" key to match the C code
    return jsonify({"explanation": explanation})

  except Exception as e:
    print(f"🚨 ERROR calling Gemini API: {e}")
    return jsonify({"explanation": f"AI analysis failed: {e}"})

# --- END OF FIX ---


if __name__ == "__main__":
  app.run(port=5000, debug=False, use_reloader=False)
