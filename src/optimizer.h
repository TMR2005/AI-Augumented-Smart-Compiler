#ifndef OPTIMIZER_H
#define OPTIMIZER_H

#include "ir_gen.h"

/**
 * @brief Optimizes the given Three-Address Code (TAC) instruction list.
 * * This function applies simple peephole optimizations like constant folding.
 * It modifies the instruction list in place.
 * * @param head A pointer to the head of the TAC instruction list.
 */
void optimize_ir(TACInstruction **head);


#endif // OPTIMIZER_H
