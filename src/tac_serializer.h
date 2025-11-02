#ifndef TAC_SERIALIZER_H
#define TAC_SERIALIZER_H

#include "ir_gen.h"  // Your friends' TAC structures


// Serialize TAC to file
int serialize_tac_to_file(TACInstruction *tac_list, const char *filename);

// Deserialize TAC from file (for importing optimized version)
TACInstruction* deserialize_tac_from_file(const char *filename);

// Helper: Convert single instruction to string
void tac_instruction_to_string(TACInstruction *instr, char *buffer, size_t bufsize);

#endif