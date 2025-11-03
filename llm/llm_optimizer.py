import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel
import os
import random
import re
from flask import Flask, request, jsonify

# --- Configuration ---
BASE_MODEL_NAME = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
# 💡 IMPORTANT: Update this path to your NEW model trained on the CoT dataset
ADAPTER_PATH = "llm/models/tinyllama-tac-optimizer-v2" # Suggested new name

# --- 1. SYSTEM PROMPT (UPDATED FOR CHAIN-OF-THOUGHT) ---
SYSTEM_PROMPT = """You are an expert compiler optimization assistant. Your goal is to reason step-by-step to simplify Three-Address Code (TAC).

**Your Process:**
1.  First, provide a step-by-step explanation of your optimization plan. Each step must be a comment prefixed with '//'.
2.  After your explanation, on new lines, provide only the final, clean, and optimized TAC.

**Rules for the Final Code:**
- Apply constant folding, copy propagation, and algebraic identities.
- Eliminate dead code identified through your reasoning.
- Preserve all necessary labels and control flow.
- Be conservative; do not guess if an optimization is complex.
"""
PROMPT_TEMPLATE = "<|user|>\n{system_prompt}\n\nOptimize this TAC:\n{tac_code}</s>\n<|assistant|>\n"

# --- Load Model ONCE (Global) ---
print("--- Loading Base Model (This will take a moment) ---")
quant_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
)
model = AutoModelForCausalLM.from_pretrained(
    BASE_MODEL_NAME,
    quantization_config=quant_config,
    device_map="auto",
)
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL_NAME)

print(f"--- Loading Fine-Tuned Adapter: {ADAPTER_PATH} ---")
try:
    model = PeftModel.from_pretrained(model, ADAPTER_PATH)
    print("✅ Fine-tuned model loaded successfully. Starting server...")
except Exception as e:
    print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
    print(f"ERROR: Could not load the adapter from {ADAPTER_PATH}.")
    print(f"Details: {e}")
    print(f"!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")

# --- The TAC Interpreter (Our Verifier) ---
# (No changes needed here, the verifier code is already robust)
class TACInstruction:
    def __init__(self, result=None, arg1=None, op=None, arg2=None):
        self.result, self.arg1, self.op, self.arg2 = result, arg1, op, arg2

def parse_tac(tac_string):
    instructions = []
    normalized_code = tac_string.strip().replace(';', '\n')
    for line in normalized_code.split('\n'):
        line = line.strip()
        if not line or line.startswith('//'): continue
        if match := re.match(r"(\w+) = (\S+) ([+\-*/%&|]) (\S+)", line):
            instructions.append(TACInstruction(match.group(1), match.group(2), match.group(3), match.group(4)))
        elif match := re.match(r"(\w+) = (\S+)", line):
            instructions.append(TACInstruction(match.group(1), match.group(2)))
        elif match := re.match(r"(IFZ|IFNZ) (\S+) GOTO (\w+)", line):
            instructions.append(TACInstruction(match.group(3), match.group(2), match.group(1)))
        elif match := re.match(r"GOTO (\w+)", line):
            instructions.append(TACInstruction(match.group(1), None, "GOTO"))
        elif match := re.match(r"(\w+):", line):
            instructions.append(TACInstruction(match.group(1)))
        elif match := re.match(r"PRINT (\S+)", line):
            instructions.append(TACInstruction(None, match.group(1), "PRINT"))
    return instructions

def get_input_vars(instructions):
    defined, used = set(), set()
    for inst in instructions:
        if inst.arg1 and not inst.arg1.isdigit() and inst.arg1 not in defined: used.add(inst.arg1)
        if inst.arg2 and not inst.arg2.isdigit() and inst.arg2 not in defined: used.add(inst.arg2)
        if inst.result and not inst.result.isdigit(): defined.add(inst.result)
    return list(used)

def interpret_tac(instructions, inputs, max_steps=1000):
    memory = inputs.copy()
    pc, steps = 0, 0
    labels = {inst.result: i for i, inst in enumerate(instructions) if inst.op is None and inst.arg1 is None}
    while pc < len(instructions):
        if steps > max_steps:
            raise TimeoutError("Execution exceeded maximum steps.")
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
        elif inst.op == 'IFZ' and arg1_val == 0: pc = labels.get(inst.result, pc)
        elif inst.op == 'IFNZ' and arg1_val != 0: pc = labels.get(inst.result, pc)
        elif inst.op == 'GOTO': pc = labels.get(inst.result, pc)
        elif inst.op is None and inst.arg1: memory[inst.result] = arg1_val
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

# --- The Flask Server App ---
app = Flask(__name__)

@app.route("/optimize", methods=["POST"])
def optimize():
    unoptimized_tac = request.json.get("tac", "")
    if not unoptimized_tac:
        return jsonify({"error": "No 'tac' field in request"}), 400

    prompt = PROMPT_TEMPLATE.format(system_prompt=SYSTEM_PROMPT, tac_code=unoptimized_tac)
    inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
    output = model.generate(**inputs, max_new_tokens=512, pad_token_id=tokenizer.eos_token_id)
    optimized_tac_raw = tokenizer.decode(output[0], skip_special_tokens=True)

    print(f"\n--- RAW MODEL OUTPUT ---\n{optimized_tac_raw}\n------------------------\n")

    try:
        result_raw = optimized_tac_raw.split("<|assistant|>")[1].strip()
    except IndexError:
        result_raw = ""

    # --- 2. CRITICAL CHANGE: PARSE CoT OUTPUT ---
    # This block now intelligently separates reasoning from the final code.
    final_code_lines = []
    if result_raw:
        for line in result_raw.splitlines():
            stripped_line = line.strip()
            # Ignore comments, empty lines, and other artifacts
            if stripped_line.startswith("//") or not stripped_line:
                continue
            final_code_lines.append(stripped_line)
    
    optimized_tac_clean = "\n".join(final_code_lines)
    # ---------------------------------------------

    if not optimized_tac_clean:
        print("[Fallback] LLM returned no usable code instructions.")
        return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

    is_safe = check_equivalence(unoptimized_tac, optimized_tac_clean)

    if is_safe:
        return jsonify({"optimized_tac": optimized_tac_clean, "verified": True})
    else:
        print("[Fallback] LLM optimization failed verification. Returning original code.")
        return jsonify({"optimized_tac": unoptimized_tac, "verified": False})

if __name__ == "__main__":
    app.run(port=5000, debug=True, use_reloader=False)