#ifndef CODEGEN_H
#define CODEGEN_H

#include "ir_gen.h"
#include <stdio.h>

/**
 * @brief Generates MIPS assembly code from a list of TAC instructions.
 *
 * @param head A pointer to the head of the TAC instruction list.
 * @param output_file A file pointer to write the generated assembly code to.
 */
void generate_mips(TACInstruction *head, FILE *output_file);

#endif // CODEGEN_H

