#include "tac_serializer.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <ctype.h>

// Helper to convert an Address to a string
static void sprint_address(char* buf, size_t size, Address addr) {
    if (addr.type == ADDR_EMPTY) {
        buf[0] = '\0';
    } else if (addr.type == ADDR_VAR) {
        // Ensure name is not NULL before using it
        if (addr.content.name) {
            snprintf(buf, size, "%s", addr.content.name);
        } else {
            buf[0] = '\0'; // Handle NULL name gracefully
        }
    } else if (addr.type == ADDR_CONST) {
        snprintf(buf, size, "%d", addr.content.value);
    }
}

void tac_instruction_to_string(TACInstruction *instr, char *buffer, size_t bufsize) {
    char res_str[64], arg1_str[64], arg2_str[64];
    sprint_address(res_str, sizeof(res_str), instr->result);
    sprint_address(arg1_str, sizeof(arg1_str), instr->arg1);
    sprint_address(arg2_str, sizeof(arg2_str), instr->arg2);

    switch(instr->op) {
        case OP_ADD:
            snprintf(buffer, bufsize, "%s = %s + %s", res_str, arg1_str, arg2_str);
            break;
        case OP_SUB:
            snprintf(buffer, bufsize, "%s = %s - %s", res_str, arg1_str, arg2_str);
            break;
        case OP_MUL:
            snprintf(buffer, bufsize, "%s = %s * %s", res_str, arg1_str, arg2_str);
            break;
        case OP_DIV:
            snprintf(buffer, bufsize, "%s = %s / %s", res_str, arg1_str, arg2_str);
            break;
        case OP_MOD:
            snprintf(buffer, bufsize, "%s = %s %% %s", res_str, arg1_str, arg2_str);
            break;
        
        // --- THIS IS THE FIX (PART 1) ---
        case OP_LT:
            snprintf(buffer, bufsize, "%s = %s < %s", res_str, arg1_str, arg2_str);
            break;
        case OP_GT:
            snprintf(buffer, bufsize, "%s = %s > %s", res_str, arg1_str, arg2_str);
            break;
        case OP_EQ:
            snprintf(buffer, bufsize, "%s = %s = %s", res_str, arg1_str, arg2_str);
            break;
        // --- END FIX ---

        case OP_ASSIGN:
            snprintf(buffer, bufsize, "%s = %s", res_str, arg1_str);
            break;
        case OP_LABEL:
            snprintf(buffer, bufsize, "%s:", res_str);
            break;
        case OP_GOTO:
            snprintf(buffer, bufsize, "GOTO %s", res_str);
            break;
        case OP_IFZ:
            snprintf(buffer, bufsize, "IFZ %s GOTO %s", arg1_str, res_str);
            break;
        case OP_PRINT:
            snprintf(buffer, bufsize, "PRINT %s", arg1_str);
            break;
        default:
            snprintf(buffer, bufsize, "; unknown instruction (opcode: %d)", instr->op);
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
        Address operands[] = {curr->result, curr->arg1, curr->arg2};
        for (int i = 0; i < 3; ++i) {
            if (operands[i].type == ADDR_VAR && strlen(operands[i].content.name) >= 64) {
                fprintf(stderr, "TAC name exceeds 63 bytes\n");
                fclose(fp);
                return -1;
            }
        }
        tac_instruction_to_string(curr, line, sizeof(line));
        fprintf(fp, "%s\n", line);
        curr = curr->next;
    }
    
    int failed = ferror(fp);
    if (fclose(fp) || failed) return -1;
    return 0;
}


// Helper to create an address from a string (e.g., "10" -> CONST, "x" -> VAR)
static void create_address_from_string(Address *addr, const char* str) {
    if (str == NULL || strlen(str) == 0) {
        addr->type = ADDR_EMPTY;
    } else if (isdigit(str[0]) || (str[0] == '-' && isdigit(str[1]))) {
        addr->type = ADDR_CONST;
        addr->content.value = atoi(str);
    } else {
        addr->type = ADDR_VAR;
        addr->content.name = strdup(str);
    }
}

TACInstruction* deserialize_tac_from_file(const char *filename) {
    FILE *fp = fopen(filename, "r");
    if (!fp) {
        return NULL;
    }
    char buf[256];
    TACInstruction *head = NULL, *tail = NULL;
    while (fgets(buf, sizeof(buf), fp)) {
        // Trim newline
        char *nl = strchr(buf, '\n');
        if (nl) *nl = '\0';
        char *cr = strchr(buf, '\r');
        if (cr) *cr = '\0';


        // Skip empty or comment lines
        if (buf[0] == '\0' || buf[0] == ';') continue;

        TACInstruction *inst = calloc(1, sizeof(TACInstruction));
        char res_str[64]={0}, s1[64]={0}, s2[64]={0};

        // --- THIS IS THE FIX (PART 2) ---
        // Note: sscanf is brittle, but we are making it complete.
        // We also clean up the 'matched' variable which was unused.
        if (!strncmp(buf, "IFZ ", 4) && sscanf(buf, "IFZ %63[^ ] GOTO %63s", s1, res_str) == 2) {
            inst->op = OP_IFZ;
        } else if (!strncmp(buf, "PRINT ", 6) && sscanf(buf, "PRINT %63s", s1) == 1) {
            inst->op = OP_PRINT;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] + %63s", res_str, s1, s2) == 3) {
            inst->op = OP_ADD;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] - %63s", res_str, s1, s2) == 3) {
            inst->op = OP_SUB;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] * %63s", res_str, s1, s2) == 3) {
            inst->op = OP_MUL;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] / %63s", res_str, s1, s2) == 3) {
            inst->op = OP_DIV;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] %% %63s", res_str, s1, s2) == 3) {
            inst->op = OP_MOD;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] < %63s", res_str, s1, s2) == 3) {
            inst->op = OP_LT;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] > %63s", res_str, s1, s2) == 3) {
            inst->op = OP_GT;
        } else if (sscanf(buf, "%63[^= ] = %63[^ ] = %63s", res_str, s1, s2) == 3) {
            inst->op = OP_EQ;
        } else if (sscanf(buf, "%63[^= ] = %63s", res_str, s1) == 2) {
            inst->op = OP_ASSIGN;
        } else if (!strncmp(buf, "GOTO ", 5) && sscanf(buf, "GOTO %63s", res_str) == 1) {
            inst->op = OP_GOTO;
        } else if (buf[strlen(buf)-1] == ':' && sscanf(buf, "%63[^:]", res_str) == 1) {
            inst->op = OP_LABEL;
        } else {
            free(inst);
            free_ir(head);
            fclose(fp);
            return NULL;
        }
        // --- END FIX ---

        // Populate fields
        create_address_from_string(&inst->result, res_str);
        create_address_from_string(&inst->arg1, s1);
        create_address_from_string(&inst->arg2, s2);

        // Reject a lossy or ambiguous parse before the verified TAC reaches codegen.
        char canonical[256];
        tac_instruction_to_string(inst, canonical, sizeof(canonical));
        if (strcmp(canonical, buf)) {
            free_ir(inst);
            free_ir(head);
            fclose(fp);
            return NULL;
        }
        inst->next = NULL;
        if (!head) head = tail = inst;
        else { tail->next = inst; tail = inst; }
    }
    fclose(fp);
    return head;
}

