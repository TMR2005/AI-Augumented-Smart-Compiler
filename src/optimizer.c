#include "optimizer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

// --- Helper Data Structure for Dead Code Elimination ---
typedef struct UsedVar {
    char *name;
    struct UsedVar *next;
} UsedVar;

static bool is_var_used(UsedVar *head, const char *name) {
    UsedVar *current = head;
    while (current) {
        if (strcmp(current->name, name) == 0) {
            return true;
        }
        current = current->next;
    }
    return false;
}

static UsedVar* add_used_var(UsedVar *head, Address addr) {
    if (addr.type != ADDR_VAR || (addr.content.name[0] == 'L')) { // Ignore labels
        return head; 
    }
    if (is_var_used(head, addr.content.name)) {
        return head;
    }
    UsedVar *new_node = (UsedVar*)malloc(sizeof(UsedVar));
    new_node->name = strdup(addr.content.name);
    new_node->next = head;
    return new_node;
}

static void free_used_vars(UsedVar *head) {
    UsedVar *current = head;
    while (current) {
        UsedVar *temp = current;
        current = current->next;
        free(temp->name);
        free(temp);
    }
}

static bool is_address_var(Address addr) {
    return addr.type == ADDR_VAR && addr.content.name[0] != 'L';
}

// Helper to check if two addresses are the same variable
static bool is_same_var(Address a1, Address a2) {
    if (is_address_var(a1) && is_address_var(a2)) {
        return strcmp(a1.content.name, a2.content.name) == 0;
    }
    return false;
}

// Helper to create a new constant address
static Address create_const_addr(int value) {
    return (Address){ADDR_CONST, .content.value = value};
}

// Helper to free and replace an address's content
static void replace_address(Address *old_addr, Address new_addr) {
    // We must NOT free the old_addr->content.name here.
    // That string is "owned" by the instruction that created it (as a result)
    // or by the main free_ir function. Freeing it here causes a double free.
    
    // Copy the new address struct
    *old_addr = new_addr;
    
    // If the new address is a variable, we must strdup its name
    // so it can be safely freed later by free_ir
    if (is_address_var(new_addr)) {
        old_addr->content.name = strdup(new_addr.content.name);
    }
}


// --- Optimization Passes ---

/**
 * @brief Propagates constant values.
 * Finds `t1 = 15` and replaces uses of `t1` with `15`.
 */
static bool constant_propagation_pass(TACInstruction *head) {
    bool changed = false;
    for (TACInstruction *instr = head; instr; instr = instr->next) {
        
        // 1. Is this an assignment of a constant? (e.g., t1 = 15)
        if (instr->op == OP_ASSIGN && instr->arg1.type == ADDR_CONST && is_address_var(instr->result)) {
            
            char *target_name = instr->result.content.name;
            Address source_addr = instr->arg1; // This is the constant (e.g., 15)

            // 2. Start the inner scan from the *next* instruction
            for (TACInstruction *scanner = instr->next; scanner; scanner = scanner->next) {

                if(scanner->op == OP_LABEL) break;
                
                // 3. Check and replace arg1
                if (is_address_var(scanner->arg1) && strcmp(scanner->arg1.content.name, target_name) == 0) {
                    replace_address(&scanner->arg1, source_addr);
                    changed = true;
                }

                // 4. Check and replace arg2
                if (is_address_var(scanner->arg2) && strcmp(scanner->arg2.content.name, target_name) == 0) {
                    replace_address(&scanner->arg2, source_addr);
                    changed = true;
                }

                // 5. "Kill" condition. Did we just redefine the target?
                if (is_address_var(scanner->result) && strcmp(scanner->result.content.name, target_name) == 0) {
                    break; // Stop: The target (t1) was redefined.
                }
            }
        }
    }
    return changed;
}


/**
 * @brief Performs a simple copy propagation pass.
 * It finds simple assignments (e.g., t1 = a) and replaces subsequent
 * uses of 't1' with 'a', until 't1' or 'a' is redefined.
 */
static bool copy_propagation_pass(TACInstruction *head) {
    bool changed = false;
    for (TACInstruction *instr = head; instr; instr = instr->next) {
        
        // 1. Is this a simple copy assignment? (e.g., t1 = a)
        if (instr->op == OP_ASSIGN && is_address_var(instr->arg1) && is_address_var(instr->result)) {
            
            char *target_name = instr->result.content.name;
            Address source_addr = instr->arg1;

            // 2. Start the inner scan from the *next* instruction
            for (TACInstruction *scanner = instr->next; scanner; scanner = scanner->next) {

                if (scanner->op == OP_LABEL) break;
                
                
                // 3. Check and replace arg1
                if (is_address_var(scanner->arg1) && strcmp(scanner->arg1.content.name, target_name) == 0) {
                    replace_address(&scanner->arg1, source_addr);
                    changed = true;
                }

                // 4. Check and replace arg2
                if (is_address_var(scanner->arg2) && strcmp(scanner->arg2.content.name, target_name) == 0) {
                    replace_address(&scanner->arg2, source_addr);
                    changed = true;
                }

                // 5. "Kill" condition. Did we just redefine the target or the source?
                if (is_address_var(scanner->result)) {
                    if (strcmp(scanner->result.content.name, target_name) == 0) {
                        break; // Stop: The target (t1) was redefined.
                    }
                    if (is_address_var(source_addr) && strcmp(scanner->result.content.name, source_addr.content.name) == 0) {
                        break; // Stop: The source (a) was redefined.
                    }
                }
            }
        }
    }
    return changed;
}


// Pass 3: Algebraic Simplification
static bool algebraic_simplification_pass(TACInstruction *head) {
    bool changed = false;
    for (TACInstruction *current = head; current; current = current->next) {
        
        // Rule: x + 0 -> x  OR  0 + x -> x
        if (current->op == OP_ADD) {
            if (current->arg1.type == ADDR_CONST && current->arg1.content.value == 0) {
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, current->arg2); 
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            } else if (current->arg2.type == ADDR_CONST && current->arg2.content.value == 0) {
                current->op = OP_ASSIGN;
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }
        
        // Rule: x * 1 -> x  OR  1 * x -> x
        else if (current->op == OP_MUL) {
            if (current->arg1.type == ADDR_CONST && current->arg1.content.value == 1) {
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, current->arg2);
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            } else if (current->arg2.type == ADDR_CONST && current->arg2.content.value == 1) {
                current->op = OP_ASSIGN;
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }

        // Rule: x * 0 -> 0  OR  0 * x -> 0
        else if (current->op == OP_MUL) {
            if ((current->arg1.type == ADDR_CONST && current->arg1.content.value == 0) ||
                (current->arg2.type == ADDR_CONST && current->arg2.content.value == 0)) {
                
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, create_const_addr(0));
                // We must also free arg2 if it was a var, since it's now empty
                if(is_address_var(current->arg2)) {
                    free(current->arg2.content.name);
                }
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }

        // Rule: x - 0 -> x
        else if (current->op == OP_SUB) {
            if (current->arg2.type == ADDR_CONST && current->arg2.content.value == 0) {
                current->op = OP_ASSIGN;
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }

        // Rule: x - x -> 0
        else if (current->op == OP_SUB) {
            if (is_same_var(current->arg1, current->arg2)) {
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, create_const_addr(0));
                // We must also free arg2's string
                if(is_address_var(current->arg2)) {
                    free(current->arg2.content.name);
                }
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }
    }
    return changed;
}


// Pass 4: Constant Folding (no changes to this logic)
static bool constant_folding_pass(TACInstruction *head) {
    bool changed = false;
    TACInstruction *current = head;
    while (current) {
        if (current->op >= OP_ADD && current->op <= OP_MOD) { 
            if (current->arg1.type == ADDR_CONST && current->arg2.type == ADDR_CONST) {
                
                int val1 = current->arg1.content.value;
                int val2 = current->arg2.content.value;
                int result_val = 0;
                
                // Keep trapping expressions in the IR. MIPS add/sub/mul wrap.
                if ((current->op == OP_DIV || current->op == OP_MOD) &&
                    (!val2 || (val1 == INT32_MIN && val2 == -1))) {
                    current = current->next;
                    continue;
                }
                switch (current->op) {
                    case OP_ADD: result_val = (int32_t)((uint32_t)val1 + val2); break;
                    case OP_SUB: result_val = (int32_t)((uint32_t)val1 - val2); break;
                    case OP_MUL: result_val = (int32_t)((uint32_t)val1 * val2); break;
                    case OP_DIV: result_val = val1 / val2; break;
                    case OP_MOD: result_val = val1 % val2; break;
                    default: break;
                }
                current->op = OP_ASSIGN;
                current->arg1.type = ADDR_CONST;
                current->arg1.content.value = result_val;
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }
        current = current->next;
    }
    return changed;
}

// Pass 5: Dead Code Elimination
static bool dead_code_elimination_pass(TACInstruction **head) {
    bool changed = false;
    UsedVar *used_vars = NULL;
    // Mark Phase: Build a list of all used variables
    for (TACInstruction *instr = *head; instr; instr = instr->next) {
        used_vars = add_used_var(used_vars, instr->arg1);
        used_vars = add_used_var(used_vars, instr->arg2);
    }
    
    TACInstruction *current = *head;
    TACInstruction *prev = NULL;
    // Sweep Phase: Remove instructions that define unused temporaries
    while (current) {
        bool is_dead = false;
        // An instruction is dead if its result is a temporary (starts with 't')
        // AND that temporary is never used as an argument anywhere else.
        if (is_address_var(current->result) && current->result.content.name[0] == 't') {
            if (!is_var_used(used_vars, current->result.content.name)) {
                is_dead = true;
            }
        }

        if (is_dead) {
            changed = true;
            TACInstruction *temp = current;
            if (prev) { // Removing a middle or end node
                prev->next = current->next;
            } else { // Removing the head node
                *head = current->next;
            }
            current = current->next;
            
            // We must call the *real* free_ir function to safely
            // free this instruction and all strings it owns.
            temp->next = NULL; 
            free_ir(temp); 

        } else {
            prev = current;
            current = current->next;
        }
    }
    
    free_used_vars(used_vars);
    return changed;
}


// --- Main Optimizer Function ---
void optimize_ir(TACInstruction **head) {
    bool changed = true;
    while (changed) {
        // Run passes repeatedly until the code stabilizes (no more changes)
        changed = false;
        // This order is powerful:
        // Propagate values -> Simplify algebra -> Fold constants -> Remove dead code
        if (constant_propagation_pass(*head)) changed = true;
        if (copy_propagation_pass(*head)) changed = true;
        if (algebraic_simplification_pass(*head)) changed = true;
        if (constant_folding_pass(*head)) changed = true;
        if (dead_code_elimination_pass(head)) changed = true;
    }
}

