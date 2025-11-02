#include "optimizer.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>

// --- Helper Data Structure for Dead Code Elimination ---
// (This code is unchanged)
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

// Helper to check if an address is a variable (not const or empty)
static bool is_address_var(Address addr) {
    return addr.type == ADDR_VAR && addr.content.name[0] != 'L';
}

// Helper to free and replace an address's content
static void replace_address(Address *old_addr, Address new_addr) {
    // Free the old name if it was a variable
    if (is_address_var(*old_addr)) {
        free(old_addr->content.name);
    }
    
    // Copy the new address struct
    *old_addr = new_addr;
    
    // If the new address is a variable, we must strdup its name
    // so it can be safely freed later by free_ir
    if (is_address_var(new_addr)) {
        old_addr->content.name = strdup(new_addr.content.name);
    }
}


// --- Optimization Passes ---

// *** NEW PASS: Copy Propagation ***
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


// Pass 2: Algebraic Simplification (unchanged)
static bool algebraic_simplification_pass(TACInstruction *head) {
    bool changed = false;
    for (TACInstruction *current = head; current; current = current->next) {
        
        // Rule: x + 0 -> x  OR  0 + x -> x
        if (current->op == OP_ADD) {
            if (current->arg1.type == ADDR_CONST && current->arg1.content.value == 0) {
                // 0 + x -> x
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, current->arg2); // arg1 is now arg2
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            } else if (current->arg2.type == ADDR_CONST && current->arg2.content.value == 0) {
                // x + 0 -> x
                current->op = OP_ASSIGN;
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }
        
        // Rule: x * 1 -> x  OR  1 * x -> x
        else if (current->op == OP_MUL) {
            if (current->arg1.type == ADDR_CONST && current->arg1.content.value == 1) {
                // 1 * x -> x
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, current->arg2);
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            } else if (current->arg2.type == ADDR_CONST && current->arg2.content.value == 1) {
                // x * 1 -> x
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
                replace_address(&current->arg1, (Address){ADDR_CONST, .content.value = 0});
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
            if (is_address_var(current->arg1) && is_address_var(current->arg2) &&
                strcmp(current->arg1.content.name, current->arg2.content.name) == 0) {
                
                current->op = OP_ASSIGN;
                replace_address(&current->arg1, (Address){ADDR_CONST, .content.value = 0});
                current->arg2.type = ADDR_EMPTY;
                changed = true;
            }
        }
    }
    return changed;
}


// Pass 3: Constant Folding (no changes to this logic)
static bool constant_folding_pass(TACInstruction *head) {
    bool changed = false;
    TACInstruction *current = head;
    while (current) {
        if (current->op >= OP_ADD && current->op <= OP_MOD) { 
            if (current->arg1.type == ADDR_CONST && current->arg2.type == ADDR_CONST) {
                
                int val1 = current->arg1.content.value;
                int val2 = current->arg2.content.value;
                int result_val = 0;
                
                switch (current->op) {
                    case OP_ADD: result_val = val1 + val2; break;
                    case OP_SUB: result_val = val1 - val2; break;
                    case OP_MUL: result_val = val1 * val2; break;
                    case OP_DIV: if (val2 != 0) result_val = val1 / val2; else continue; break;
                    case OP_MOD: if (val2 != 0) result_val = val1 % val2; else continue; break;
                    default: continue;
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

// Pass 4: Dead Code Elimination (no changes to this logic)
static bool dead_code_elimination_pass(TACInstruction **head) {
    bool changed = false;
    UsedVar *used_vars = NULL;
    for (TACInstruction *instr = *head; instr; instr = instr->next) {
        used_vars = add_used_var(used_vars, instr->arg1);
        used_vars = add_used_var(used_vars, instr->arg2);
    }
    
    TACInstruction *current = *head;
    TACInstruction *prev = NULL;
    while (current) {
        bool is_dead = false;
        if (is_address_var(current->result) && current->result.content.name[0] == 't') {
            if (!is_var_used(used_vars, current->result.content.name)) {
                is_dead = true;
            }
        }

        if (is_dead) {
            changed = true;
            TACInstruction *temp = current;
            if (prev) {
                prev->next = current->next;
            } else {
                *head = current->next;
            }
            current = current->next;
            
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
        if (algebraic_simplification_pass(*head)) changed = true;
        if (constant_folding_pass(*head)) changed = true;
        if (copy_propagation_pass(*head)) changed = true;
        if (dead_code_elimination_pass(head)) changed = true;
    }
}
