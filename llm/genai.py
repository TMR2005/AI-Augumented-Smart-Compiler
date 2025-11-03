import json
import re

# --- CONFIGURATION ---
# 🛑 Point this to your dataset with {"input": "...", "output": "..."} format
INPUT_FILENAME = "cot_dataset.jsonl" 
# This will be the name of the final, correctly formatted output file
OUTPUT_FILENAME = "cot_dataset.jsonl"

def analyze_transformation(input_tac, output_tac):
    """
    Analyzes the differences between input and output TAC to generate
    a Chain-of-Thought explanation. This version includes better logic
    for identifying loop-invariant code motion.
    """
    input_lines = [line.strip() for line in input_tac.strip().split('\n') if line.strip()]
    output_lines_clean = [line.strip() for line in output_tac.strip().split('\n') if line.strip() and not line.strip().startswith('//')]
    
    steps = []
    
    # --- 1. Detect Loop-Invariant Code Motion ---
    loop_label_match = re.search(r"(L_\w+):", input_tac)
    if loop_label_match:
        loop_label = loop_label_match.group(1)
        try:
            # Find the line just before the loop label in the *output*
            output_loop_start_index = [i for i, line in enumerate(output_lines_clean) if line.startswith(loop_label)][0]
            if output_loop_start_index > 0:
                line_before_loop = output_lines_clean[output_loop_start_index - 1]
                
                # Check if this line existed *inside* the loop in the *input*
                if line_before_loop in input_lines:
                    input_line_index = input_lines.index(line_before_loop)
                    input_loop_start_index = input_lines.index(f"{loop_label}:")
                    if input_line_index > input_loop_start_index:
                        steps.append(f"Identified loop-invariant code '{line_before_loop}' and moved it outside the loop for efficiency.")
        except (IndexError, ValueError):
            pass # Loop structure not clear, skip this check

    # --- 2. Detect Strength Reduction ---
    for iline in input_lines:
        if match := re.match(r"(\w+) = (\w+) \* (2|4|8|16|32)", iline):
            var, base, num = match.groups()
            shift = int(num).bit_length() - 1
            if f"{var} = {base} << {shift}" in output_tac:
                steps.append(f"Reduced strength of multiplication '{iline}' to a bitwise shift.")
        elif match := re.match(r"(\w+) = (\w+) % (2|4|8|16|32)", iline):
            var, base, num = match.groups()
            mask = int(num) - 1
            if f"{var} = {base} & {mask}" in output_tac:
                steps.append(f"Reduced strength of modulo '{iline}' to a bitwise AND.")

    # --- 3. Detect Constant Folding ---
    folded_vars = {}
    for iline in input_lines:
        if match := re.match(r"(\w+) = (\-?\d+) ([+\-*/]) (\-?\d+)", iline):
            if iline not in output_tac:
                var, v1, op, v2 = match.groups()
                try:
                    result = int(eval(f"{v1} {op} {v2}"))
                    folded_vars[var] = result
                    steps.append(f"Folded constant expression '{iline}' into the value {result}.")
                except ZeroDivisionError:
                    continue
    
    # --- 4. Detect Dead Code Elimination (after constant jump) ---
    if any(re.match(r"IF(Z|NZ)\s+0", line) for line in input_lines):
        removed_lines = set(input_lines) - set(output_lines_clean)
        if len(removed_lines) > 1: # More than just the jump itself was changed
             steps.append("Identified and removed unreachable dead code following a constant conditional jump.")

    # --- Fallback explanation if no specific pattern was found ---
    if not steps:
        if input_tac != "\n".join(output_lines_clean):
             steps.append("Applied general algebraic simplifications, copy propagation, and constant propagation.")
        else:
             steps.append("No optimization opportunities found for this pattern.")

    # --- 5. Generate Final CoT Output ---
    final_explanation = ""
    # Use set to ensure unique steps
    for i, step in enumerate(sorted(list(set(steps)))):
        final_explanation += f"// Step {i+1}: {step}\n"
    
    # The final output is the explanation followed by the clean code from the original output
    final_output = final_explanation + "\n".join(output_lines_clean)
    return final_output

# --- Main Script Logic ---
if __name__ == "__main__":
    print(f"Reading from '{INPUT_FILENAME}'...")
    try:
        with open(INPUT_FILENAME, 'r') as f_in:
            lines = f_in.readlines()
    except FileNotFoundError:
        print(f"🚨 ERROR: Input file not found at '{INPUT_FILENAME}'.")
        print("   Please make sure the dataset file is in the same directory as this script.")
        exit()

    print(f"Found {len(lines)} examples. Generating CoT explanations in 'messages' format...")
    
    with open(OUTPUT_FILENAME, 'w') as f_out:
        for i, line in enumerate(lines):
            try:
                data = json.loads(line)
                input_tac = data['input']
                # The 'output' might have CoT comments from a previous run, clean them out.
                output_code_only = "\n".join([l for l in data['output'].split('\n') if not l.strip().startswith('//')])
                
                # Generate the full CoT explanation + code
                cot_output = analyze_transformation(input_tac, output_code_only)
                
                # ✅ FIX: Create the new JSON object in the correct "messages" format
                new_entry_data = {
                    "messages": [
                        {"role": "user", "content": input_tac},
                        {"role": "assistant", "content": cot_output}
                    ]
                }
                
                # Write the correctly formatted JSON object to the output file
                f_out.write(json.dumps(new_entry_data) + "\n")
                
                if (i + 1) % 250 == 0:
                    print(f"  Processed {i+1}/{len(lines)} examples...")

            except (json.JSONDecodeError, KeyError) as e:
                print(f"⚠️ Warning: Skipping malformed line {i+1}: {e}")

    print("\n" + "="*50)
    print(f"✅ Successfully generated CoT dataset at '{OUTPUT_FILENAME}'")
    print("   You can now use this file with the 'create_rag_index.py' script.")
    print("="*50)