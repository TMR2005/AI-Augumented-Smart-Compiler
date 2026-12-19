import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel
import os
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