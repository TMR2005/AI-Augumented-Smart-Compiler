import torch
from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
from peft import PeftModel

# Define the paths
base_model_name = "TinyLlama/TinyLlama-1.1B-Chat-v1.0"
adapter_path = "llm/models/tinyllama-tac-optimizer"

print("1. Loading base model (TinyLlama 1.1B)...")

# Use 4-bit quantization to load the base model efficiently
quant_config = BitsAndBytesConfig(
    load_in_4bit=True,
    bnb_4bit_quant_type="nf4",
    bnb_4bit_compute_dtype=torch.float16,
)

model = AutoModelForCausalLM.from_pretrained(
    base_model_name,
    quantization_config=quant_config,
    device_map="auto",
)
tokenizer = AutoTokenizer.from_pretrained(base_model_name)

print(f"2. Loading LoRA adapter from: {adapter_path}")
# 3. Load the LoRA adapter and merge it with the base model
model = PeftModel.from_pretrained(model, adapter_path)

print("✅ Fine-tuned model loaded successfully!")

# 4. Now, use the model for inference!
unoptimized_tac = "t1 = a * 2\nt2 = 4\nt3 = t1 + t2\nt4 = a * 2\nt5 = t3 + t4"
prompt_template = f"<|user|>\nOptimize this TAC:\n{unoptimized_tac}</s>\n<|assistant|>\n"

print(f"\nSending prompt:\n{prompt_template}")

# Tokenize the prompt
inputs = tokenizer(prompt_template, return_tensors="pt").to(model.device)

# Generate the output
output = model.generate(**inputs, max_new_tokens=50)

# Decode and print the result
optimized_tac = tokenizer.decode(output[0], skip_special_tokens=True)

print("--- Model Output ---")
# The output will include your original prompt, so we just print the new part
# This simple split works because of the clear assistant tag
try:
    result = optimized_tac.split("<|assistant|>")[1].strip()
    print(result)
except IndexError:
    print(optimized_tac) # Fallback in case the split fails