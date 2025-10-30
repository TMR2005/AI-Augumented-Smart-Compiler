#include "optimizer.h"
#include <stdio.h>
#include "ir_gen.h" // Include for OpCode enums and struct definitions

/**
 * @brief Optimizes the given Three-Address Code (TAC) instruction list.
 *
 * This function iterates through the TAC list and applies constant folding.
 * For example, if it finds an instruction like `t1 = 5 + 10`, it will
 * replace it with `t1 = 15`. This modifies the instruction list in-place.
 *
 * @param head A pointer to the head of the TAC instruction list.
 */
void optimize_ir(TACInstruction *head) {
    TACInstruction *current = head;
    while (current) {
        // We are looking for binary operations where both arguments are constants.
        if (current->op >= OP_ADD && current->op <= OP_MOD) { 
            if (current->arg1.type == ADDR_CONST && current->arg2.type == ADDR_CONST) {
                
                int val1 = current->arg1.content.value;
                int val2 = current->arg2.content.value;
                int result_val = 0;

                // Perform the calculation at compile time
                switch (current->op) {
                    case OP_ADD: result_val = val1 + val2; break;
                    case OP_SUB: result_val = val1 - val2; break;
                    case OP_MUL: result_val = val1 * val2; break;
                    case OP_DIV: 
                        if (val2 != 0) {
                            result_val = val1 / val2;
                        } else {
                            current = current->next;
                            continue; 
                        }
                        break;
                    case OP_MOD:
                         if (val2 != 0) {
                            result_val = val1 % val2;
                        } else {
                            current = current->next;
                            continue;
                        }
                        break;
                    default: // Should not happen
                        current = current->next;
                        continue;
                }

                // Now, "fold" the instruction:
                current->op = OP_ASSIGN;
                current->arg1.type = ADDR_CONST;
                current->arg1.content.value = result_val;
                
                // The second argument is no longer needed, and its memory (if any)
                // should be freed. Constants don't have allocated names, so this is safe.
                current->arg2.type = ADDR_EMPTY;
            }
        }
        current = current->next;
    }
}