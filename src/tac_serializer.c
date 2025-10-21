#include "tac_serializer.h"
#include <stdio.h>
#include <string.h>

void tac_instruction_to_string(TACInstruction *instr, char *buffer, size_t bufsize) {
    switch(instr->op) {
        case OP_ADD:
            snprintf(buffer, bufsize, "%s = %s + %s", 
                     instr->result, instr->arg1, instr->arg2);
            break;
        case OP_SUB:
            snprintf(buffer, bufsize, "%s = %s - %s", 
                     instr->result, instr->arg1, instr->arg2);
            break;
        case OP_MUL:
            snprintf(buffer, bufsize, "%s = %s * %s", 
                     instr->result, instr->arg1, instr->arg2);
            break;
        case OP_DIV:
            snprintf(buffer, bufsize, "%s = %s / %s", 
                     instr->result, instr->arg1, instr->arg2);
            break;
        case OP_MOD:
            snprintf(buffer, bufsize, "%s = %s %% %s", 
                     instr->result, instr->arg1, instr->arg2);
            break;
        case OP_ASSIGN:
            snprintf(buffer, bufsize, "%s = %s", 
                     instr->result, instr->arg1);
            break;
        case OP_LABEL:
            snprintf(buffer, bufsize, "%s:", instr->result);
            break;
        case OP_GOTO:
            snprintf(buffer, bufsize, "goto %s", instr->result);
            break;
        default:
            snprintf(buffer, bufsize, "; unknown instruction");
    }
}

int serialize_tac_to_file(TACInstruction *tac_list, const char *filename) {
    FILE *fp = fopen(filename, "w");
    if (!fp) {
        fprintf(stderr, "Error: Cannot open %s for writing\n", filename);
        return -1;
    }
    
    char line[256];
    TACInstruction *curr = tac_list;
    
    while (curr != NULL) {
        tac_instruction_to_string(curr, line, sizeof(line));
        fprintf(fp, "%s\n", line);
        curr = curr->next;
    }
    
    fclose(fp);
    printf("TAC serialized to %s\n", filename);
    return 0;
}

// Deserialization (for importing optimized TAC back)
// This is complex - you may skip this for standalone mode
// and just manually inspect optimized_TAC.txt
TACInstruction* deserialize_tac_from_file(const char *filename) {
    // TODO: Implement TAC parsing if you want full round-trip
    // For standalone mode, this is optional
    return NULL;
}