import random
import json

# --- Configuration ---
NUM_EXAMPLES_PER_TYPE = 250
OUTPUT_FILENAME = "optimized_tac_dataset.jsonl"

# --- Helper Functions ---
def get_vars(count):
    return random.sample([f"t{i}" for i in range(50)], count)

def get_user_vars(count):
    return random.sample(['a', 'b', 'c', 'x', 'y', 'z', 'val', 'index', 'n'], count)

def format_as_jsonl(input_tac, output_tac):
    return json.dumps({"input": input_tac.strip(), "output": output_tac.strip()})

# --- Generator for Constant Folding & Propagation ---
def generate_constant_folding():
    t_vars = get_vars(3)
    user_var = get_user_vars(1)[0]
    op1, op2 = random.choice(['+', '-', '*']) , random.choice(['+', '-', '*', '/'])
    
    val1, val2, val3 = random.randint(2, 50), random.randint(2, 20), random.randint(2, 10)
    
    # Calculate final result
    res1 = eval(f"{val1} {op1} {val2}")
    if op2 == '/' and res1 == 0: res1 = val3 * 2 # Avoid division by zero
    res2 = int(eval(f"{res1} {op2} {val3}"))

    input_tac = f"{t_vars[0]} = {val1} {op1} {val2}\n{t_vars[1]} = {t_vars[0]} {op2} {val3}\n{user_var} = {t_vars[1]}"
    output_tac = f"{user_var} = {res2}"
    return format_as_jsonl(input_tac, output_tac)

# --- Generator for Algebraic Identities & Strength Reduction ---
def generate_strength_reduction():
    user_var, temp_var = get_user_vars(2)
    power_of_2 = random.choice([2, 4, 8, 16])
    shift_amount = power_of_2.bit_length() - 1
    
    op_type = random.choice(['mul', 'div', 'mod', 'add_zero', 'mul_one', 'mul_zero'])
    
    if op_type == 'mul':
        input_tac = f"{temp_var} = {user_var} * {power_of_2}"
        output_tac = f"{temp_var} = {user_var} << {shift_amount}"
    elif op_type == 'div':
        input_tac = f"{temp_var} = {user_var} / {power_of_2}"
        output_tac = f"{temp_var} = {user_var} >> {shift_amount}"
    elif op_type == 'mod':
        input_tac = f"{temp_var} = {user_var} % {power_of_2}"
        output_tac = f"{temp_var} = {user_var} & {power_of_2 - 1}"
    elif op_type == 'add_zero':
        input_tac = f"{temp_var} = {user_var} + 0"
        output_tac = f"{temp_var} = {user_var}"
    elif op_type == 'mul_one':
        input_tac = f"{temp_var} = {user_var} * 1"
        output_tac = f"{temp_var} = {user_var}"
    else: # mul_zero
        input_tac = f"{temp_var} = {user_var} * 0"
        output_tac = f"{temp_var} = 0"

    return format_as_jsonl(input_tac, output_tac)

# --- Generator for Common Subexpression Elimination (CSE) ---
def generate_cse():
    v1, v2, v3, res1, res2 = get_user_vars(5)
    t = get_vars(2)
    op = random.choice(['+', '-', '*'])
    
    common_expr = f"{v1} {op} {v2}"
    
    input_tac = (f"{t[0]} = {common_expr}\n"
                 f"{res1} = {t[0]} * 4\n"
                 f"// ... other code ...\n"
                 f"{t[1]} = {common_expr}\n"
                 f"{res2} = {t[1]} + {v3}")

    output_tac = (f"{t[0]} = {common_expr}\n"
                  f"{res1} = {t[0]} * 4\n"
                  f"// ... other code ...\n"
                  f"{res2} = {t[0]} + {v3}")
    return format_as_jsonl(input_tac, output_tac)

# --- Generator for Dead Code Elimination via Control Flow ---
def generate_dead_code():
    v1, v2, v3 = get_user_vars(3)
    t1 = get_vars(1)[0]
    label = f"L{random.randint(0, 20)}"
    
    # Type 1: Unconditional GOTO makes next lines dead
    input_tac_1 = (f"{v1} = 10\n"
                   f"GOTO {label}\n"
                   f"{v2} = {v1} + 5\n"
                   f"PRINT {v2}\n"
                   f"{label}:\n"
                   f"{v3} = {v1} * 2")
    output_tac_1 = (f"{v1} = 10\n"
                    f"GOTO {label}\n"
                    f"{label}:\n"
                    f"{v3} = {v1} * 2")

    # Type 2: Constant conditional GOTO
    input_tac_2 = (f"{t1} = 10 - 10\n"
                   f"IFZ {t1} GOTO {label}\n"
                   f"{v1} = 100\n"
                   f"PRINT {v1}\n"
                   f"{label}:\n"
                   f"{v2} = 5")
    output_tac_2 = (f"{t1} = 0\n" # Constant folding can still happen
                    f"IFZ {t1} GOTO {label}\n"
                    f"{label}:\n"
                    f"{v2} = 5")
    
    # Choose one type randomly
    if random.choice([True, False]):
        return format_as_jsonl(input_tac_1, output_tac_1)
    else:
        return format_as_jsonl(input_tac_2, output_tac_2)

# --- Generator for Loop Invariant Code Motion ---
def generate_loop_invariant():
    loop_var = "i"
    limit_var, x, y, arr = get_user_vars(4)
    t_inv, t_loop = get_vars(2)
    label = f"L_LOOP_{random.randint(0, 20)}"
    
    invariant_expr = f"{x} * {y}"

    input_tac = (f"{loop_var} = 0\n"
                 f"{label}:\n"
                 f"{t_inv} = {invariant_expr}\n"
                 f"{t_loop} = {loop_var} * {t_inv}\n"
                 f"{arr}[{t_loop}] = {t_inv}\n"
                 f"{loop_var} = {loop_var} + 1\n"
                 f"IF {loop_var} < {limit_var} GOTO {label}")

    output_tac = (f"{loop_var} = 0\n"
                  f"{t_inv} = {invariant_expr}\n"
                  f"{label}:\n"
                  f"{t_loop} = {loop_var} * {t_inv}\n"
                  f"{arr}[{t_loop}] = {t_inv}\n"
                  f"{loop_var} = {loop_var} + 1\n"
                  f"IF {loop_var} < {limit_var} GOTO {label}")
    return format_as_jsonl(input_tac, output_tac)


# --- Main Generation Logic ---
if __name__ == "__main__":
    dataset = []
    print("Generating dataset...")

    generators = {
        "Constant Folding": generate_constant_folding,
        "Strength Reduction": generate_strength_reduction,
        "Common Subexpression Elimination": generate_cse,
        "Dead Code Elimination": generate_dead_code,
        "Loop Invariant Code Motion": generate_loop_invariant
    }

    for name, func in generators.items():
        print(f"-> Generating {NUM_EXAMPLES_PER_TYPE} examples of: {name}")
        for _ in range(NUM_EXAMPLES_PER_TYPE):
            dataset.append(func())

    print(f"\nGenerated a total of {len(dataset)} examples.")

    with open(OUTPUT_FILENAME, "w") as f:
        for entry in dataset:
            f.write(entry + "\n")

    print(f"✅ Successfully saved dataset to '{OUTPUT_FILENAME}'")