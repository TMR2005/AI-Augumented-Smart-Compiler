import os
import re
import random
import google.generativeai as genai
from flask import Flask, request, jsonify

# --- 1. Configuration ---

# 🛑
# 🛑 IMPORTANT: Set your Gemini API Key
# 🛑 You must set this in your terminal before running the script:
# 🛑 export GEMINI_API_KEY="YOUR_API_KEY_HERE"
#
API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("🚨 ERROR: Please set your GEMINI_API_KEY environment variable.")
    # exit() # We'll let it run so Flask can start, but API calls will fail

try:
    genai.configure(api_key=API_KEY)
except Exception as e:
    print(f"🚨 ERROR: Could not configure Gemini API. Is your key valid? {e}")

# *** THIS IS THE NEW, SPECIALIZED PROMPT ***
# It tells the AI that the easy work is done and its ONLY job
# is to solve the register pressure problem.
SYSTEM_PROMPT = """You are a specialist compiler optimization assistant.
You will be given Three Address Code (TAC) that has ALREADY been optimized
for constant folding, copy propagation, and algebraic simplification.

Your one and only task is to **reduce register pressure** by rewriting the
code to use fewer temporary variables at the same time.

Rules:
- Your primary goal is to re-order expressions and re-use temporary
  variables to reduce the number of "live" variables at any given point.
- The program's final logic MUST be 100% semantically equivalent.
- You MUST maintain all labels and control flow (IFZ, GOTO) correctly.
- Output ONLY the optimized TAC, line by line.
- Do not include explanations, commentary, or markdown.
"""
ERROR_ANALYZER_PROMPT = """
You are an expert, friendly C compiler assistant for a language called 'Mini C'.
Your task is to provide a short, direct, and human-readable explanation of an error.
**About 'Mini C' Language:**
- All statements MUST end with a semicolon (`;`).
- It supports `int` variables, `if/else` blocks, and a `print()` function.
**Your Task:**
1.  You will receive a line number, a generic error (like "syntax error"), and the token the parser failed on.
2.  Analyze this information to determine the *exact* problem.
3.  State the problem directly and confidently. Do NOT say "it's likely".
4.  Keep the explanation to 1-2 sentences.
**Example Input:** {"line": 5, "error": "syntax error", "token": "}"}
**Your Output:** "Error on line 5: You missed a semicolon (;) on the line just before the closing brace '}'."
"""
# --- 2. Load Gemini Model (Global) ---
print("Initializing Gemini model...")
generation_config = {
    "temperature": 0.0, # 0.0 for maximum determinism
    "top_p": 1.0,
    "top_k": 1,
    "max_output_tokens": 8192, # <-- INCREASED TOKEN LIMIT AGAIN
}
safety_settings = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
]
gemini_model = genai.GenerativeModel(
    model_name="models/gemini-2.5-flash", # <-- SWITCHED TO FLASH MODEL
    generation_config=generation_config,
    system_instruction=SYSTEM_PROMPT, # Set the new system prompt
    safety_settings=safety_settings
)

error_model = genai.GenerativeModel(
    model_name="models/gemini-1.5-flash-preview-09-2025",
    generation_config={"temperature": 0.1, "max_output_tokens": 200},
    system_instruction=ERROR_ANALYZER_PROMPT
)
print("✅ Gemini model and error analyzer initialized.")

# --- 3. The Verifier (Your Safety Net) ---
# This code is unchanged and is your most important component.
class TACInstruction:
    def __init__(self, result=None, arg1=None, op=None, arg2=None):
        self.result, self.arg1, self.op, self.arg2 = result, arg1, op, arg2
def parse_tac(tac_string):
    instructions = []
    normalized_code = tac_string.strip().replace(';', '\n')
    for line in normalized_code.split('\n'):
        line = line.strip()
        if not line or line.startswith('//') or line.startswith('#') or line.startswith(';'): continue
        
        # Pattern 1: x = y op z
        match = re.match(r"(\S+) = (\S+) ([+\-*/%]) (\S+)", line)
        if match:
            instructions.append(TACInstruction(match.group(1), match.group(2), match.group(3), match.group(4)))
            continue
        # Pattern 2: x = y
        match = re.match(r"(\S+) = (\S+)", line)
        if match:
            instructions.append(TACInstruction(match.group(1), match.group(2)))
            continue
        # Pattern 3: IFZ x GOTO L
        match = re.match(r"IFZ (\S+) GOTO (\S+)", line)
        if match:
            instructions.append(TACInstruction(match.group(2), match.group(1), "IFZ"))
            continue
        # Pattern 4: GOTO L
        match = re.match(r"GOTO (\S+)", line)
        if match:
            instructions.append(TACInstruction(match.group(1), None, "GOTO"))
            continue
        # Pattern 5: L:
        match = re.match(r"(\S+):", line)
        if match:
            instructions.append(TACInstruction(match.group(1)))
            continue
        # Pattern 6: PRINT x
        match = re.match(r"PRINT (\S+)", line)
        if match:
            instructions.append(TACInstruction(None, match.group(1), "PRINT"))
            continue
    return instructions

def get_input_vars(instructions):
    defined, used = set(), set()
    for inst in instructions:
        if inst.arg1 and not inst.arg1.isdigit() and not inst.arg1.startswith('-'):
             if inst.arg1 not in defined: used.add(inst.arg1)
        if inst.arg2 and not inst.arg2.isdigit() and not inst.arg2.startswith('-'):
             if inst.arg2 not in defined: used.add(inst.arg2)
        if inst.result and not inst.result.isdigit(): defined.add(inst.result)
    return list(used)

def interpret_tac(instructions, inputs, max_steps=1000):
    memory = inputs.copy()
    pc, steps = 0, 0
    labels = {inst.result: i for i, inst in enumerate(instructions) if inst.op is None and inst.arg1 is None}
    
    while pc < len(instructions):
        if steps > max_steps: raise TimeoutError("Execution exceeded maximum steps.")
        steps += 1
        inst = instructions[pc]
        pc += 1
        
        def get_val(arg):
            if arg is None: return 0
            if isinstance(arg, int): return arg
            if arg.isdigit() or (arg.startswith('-') and arg[1:].isdigit()): return int(arg)
            return memory.get(arg, 0)
            
        arg1_val, arg2_val = get_val(inst.arg1), get_val(inst.arg2)

        if inst.op == '+': memory[inst.result] = arg1_val + arg2_val
        elif inst.op == '-': memory[inst.result] = arg1_val - arg2_val
        elif inst.op == '*': memory[inst.result] = arg1_val * arg2_val
        elif inst.op == '/': memory[inst.result] = int(arg1_val / arg2_val) if arg2_val != 0 else 0
        elif inst.op == '%': memory[inst.result] = arg1_val % arg2_val if arg2_val != 0 else 0
        elif inst.op == 'PRINT': pass
        elif inst.op == 'IFZ':
            if arg1_val == 0: pc = labels.get(inst.result, pc)
        elif inst.op == 'GOTO': 
            pc = labels.get(inst.result, pc)
        elif not inst.op and inst.arg1: 
            memory[inst.result] = arg1_val
        elif not inst.op and inst.result: # Label
            pass
            
    return memory

def check_equivalence(tac_str_a, tac_str_b):
    try:
        instr_a, instr_b = parse_tac(tac_str_a), parse_tac(tac_str_b)
        input_vars = get_input_vars(instr_a)
        
        for _ in range(5):
            test_inputs = {var: random.randint(-100, 100) for var in input_vars}
            try:
                mem_a, mem_b = interpret_tac(instr_a, test_inputs), interpret_tac(instr_b, test_inputs)
            except TimeoutError:
                print("[Verifier] FAILED: Execution timed out. Likely infinite loop.")
                return False
                
            all_vars = set(mem_a.keys()) | set(mem_b.keys())
            for var in all_vars:
                if not var.startswith('t') and mem_a.get(var, 0) != mem_b.get(var, 0):
                    print(f"[Verifier] FAILED: Mismatch on var '{var}' ({mem_a.get(var, 0)} != {mem_b.get(var, 0)})")
                    return False
                    
        print("[Verifier] PASSED: Semantic equivalence check passed.")
        return True
    except Exception as e:
        print(f"[Verifier] FAILED: Unexpected error during verification: {e}")
        return False
print("✅ Verifier functions loaded.")

# --- 4. The Flask Server App ---
app = Flask(__name__)

@app.route("/optimize", methods=["POST"])
def optimize():
    unoptimized_tac = request.json.get("tac", "")
    if not unoptimized_tac:
        return jsonify({"error": "No 'tac' field in request"}), 400

    # 1. Build the prompt for Gemini
    prompt = f"Optimize this TAC:\n{unoptimized_tac}"
    print("\n--- Calling Gemini API... ---")
    
    try:
        # 2. Call the Gemini API
        response = gemini_model.generate_content(prompt)
        
        # *** THIS IS THE FIX ***
        # Check for a valid response BEFORE trying to access .text
        if not response.candidates or response.candidates[0].finish_reason.name != "STOP":
            finish_reason = response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN"
            print(f"🚨 ERROR: Gemini API call failed or was blocked. Finish Reason: {finish_reason}")
            
            # Check for specific safety blocking
            if finish_reason == "SAFETY":
                print("🚨 SAFETY BLOCK: The prompt or response was blocked by safety filters (false positive).")
            
            # Fallback to original code
            return jsonify({"optimized_tac": unoptimized_tac, "verified": False})
        # *** END OF FIX ***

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
@app.route("/analyze_error", methods=["POST"])
def analyze_error():
    data = request.json
    line = data.get("line")
    error = data.get("error")
    token = data.get("token")

    if not all([line, error, token]):
        return jsonify({"error": "Missing required fields"}), 400
    
    prompt = f"Error on line {line}: {error} on token {token}"
    response = error_model.generate_content(prompt)
    return jsonify({"analysis": response.text})

    try:
        response = error_model.generate_content(prompt)

        if not response.candidates or response.candidates[0].finish_reason.name != "STOP":
             finish_reason = response.candidates[0].finish_reason.name if response.candidates else "UNKNOWN"
            print(f"🚨 ERROR: Gemini API call failed. Finish Reason: {finish_reason}")
            return jsonify({"explanation": "AI analysis failed. Please check the server logs."})

        explanation = response.text.strip()
        print(f"--- AI Explanation ---\n{explanation}\n------------------------")
        return jsonify({"explanation": explanation})

    except Exception as e:
        print(f"🚨 ERROR calling Gemini API: {e}")
        return jsonify({"explanation": f"AI analysis failed: {e}"})




if __name__ == "__main__":
    if not API_KEY:
        print("="*50)
        print("🚨 ERROR: GEMINI_API_KEY environment variable not set.")
        print("Please set it before running:")
        print("export GEMINI_API_KEY=\"YOUR_KEY_HERE\"")
        print("="*50)
    else:
        app.run(port=5000, debug=True, use_reloader=False)

