#include "optimizer.h"
#include <stdio.h>

// We don't need to include stdlib.h or string.h as we are not allocating new memory here.

/**
 * @brief Optimizes the given Three-Address Code (TAC) instruction list.
 *
 * This function iterates through the TAC list and applies constant folding.
 * For example, if it finds an instruction like `t1 = 5 + 10`, it will
 * replace it with `t1 = 15`. This is a "peephole" optimization that
 * modifies the instruction list in-place.
 *
 * @param head A pointer to the head of the TAC instruction list.
 */
void optimize_ir(TACInstruction *head) {
    TACInstruction *current = head;
    while (current) {
        // We are looking for binary operations where both arguments are constants.
        if (current->op >= OP_ADD && current->op <= OP_DIV) {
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
                            // Avoid division by zero, just skip optimizing this instruction
                            current = current->next;
                            continue; 
                        }
                        break;
                    default: // Should not happen
                        current = current->next;
                        continue;
                }

                // Now, "fold" the instruction:
                // 1. Change the operation to a simple assignment.
                current->op = OP_ASSIGN;

                // 2. The new source of the assignment is a new constant with the folded value.
                current->arg1.type = ADDR_CONST;
                current->arg1.content.value = result_val;

                // 3. The second argument is no longer needed.
                current->arg2.type = ADDR_EMPTY;

                // We don't need to free the old arg names because constants don't have them.
            }
        }
        current = current->next;
    }
}
