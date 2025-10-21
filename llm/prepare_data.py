#!/usr/bin/env python3
import json
from pathlib import Path
import random 

def prepare_data():
    """Convert your datasets to TinyLlama fine-tuning format"""
    
    reviewed_examples = []
    with open("llm/prompts/reviewed_examples.jsonl") as f:
        for line in f:
            reviewed_examples.append(json.loads(line))
    
    finetuning_examples = []
    with open("llm/prompts/finetuning_dataset.jsonl") as f:
        for line in f:
            finetuning_examples.append(json.loads(line))
    
    # Convert to chat format for TinyLlama
    training_data = []
    
    system_msg = """You are a TAC optimizer. Apply constant folding, strength reduction, copy propagation, and algebraic simplification. Output only optimized TAC, no explanations."""
    
    # --- MODIFICATION IS HERE ---
    
    # Process reviewed examples
    print(f"Processing {len(reviewed_examples)} reviewed examples...")
    for ex in reviewed_examples:
        # Use the correct "output" field, not the broken "ground_truth" field
        if "original" not in ex or "output" not in ex["original"] or "input" not in ex["original"]:
            print("Skipping malformed reviewed example")
            continue
            
        input_tac = ex["original"]["input"]
        output_tac = ex["original"]["output"]  # <-- THE FIX
        
        training_data.append({
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": f"Optimize:\n{input_tac}"},
                {"role": "assistant", "content": output_tac}
            ]
        })
    
    # --- END MODIFICATION ---

    # Process finetuning examples (This part was already correct)
    print(f"Processing {len(finetuning_examples)} finetuning examples...")
    for ex in finetuning_examples:
        training_data.append({
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": f"Optimize:\n{ex['input']}"},
                {"role": "assistant", "content": ex['output']}
            ]
        })
    
    print(f"✅ Prepared {len(training_data)} total examples.")

    # 1. Shuffle the dataset for a random validation split
    print("🔀 Shuffling data...")
    random.shuffle(training_data)

    # 2. Split into training and validation sets
    val_size = len(training_data) // 10  # 10% for validation
    train_data = training_data[val_size:]
    val_data = training_data[:val_size]

    print(f"📊 Splitting data: {len(train_data)} training, {len(val_data)} validation.")

    # Ensure output directory exists
    output_dir = Path("llm/training_data")
    output_dir.mkdir(exist_ok=True)

    # 3. Save the TRAINING data (90%)
    train_output_path = output_dir / "tinyllama_train.jsonl"
    with open(train_output_path, "w") as f:
        for item in train_data:
            f.write(json.dumps(item) + "\n")
    
    # 4. Save the VALIDATION data (10%)
    val_output_path = output_dir / "tinyllama_val.jsonl"
    with open(val_output_path, "w") as f:
        for item in val_data:
            f.write(json.dumps(item) + "\n")

    print(f"💾 Saved training data to: {train_output_path}")
    print(f"💾 Saved validation data to: {val_output_path}")

if __name__ == "__main__":
    prepare_data()