#include "codegen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// --- Data Structures for Smarter Code Generation ---
typedef struct VarList {
    char *name;
    struct VarList *next;
} VarList;

#define MAX_TEMPS 100
static char* temp_map[MAX_TEMPS];

static VarList* add_user_var(VarList *head, const char* name) {
    // *** THIS IS THE FIX for Bug #1 ***
    // We ignore temporaries (t0, t1...) and labels (L0, L1...)
    if (!name || (name[0] == 't' || name[0] == 'L')) return head; 
    
    for (VarList *p = head; p != NULL; p = p->next) {
        if (strcmp(p->name, name) == 0) return head;
    }
    VarList *new_node = (VarList*)malloc(sizeof(VarList));
    new_node->name = strdup(name);
    new_node->next = head;
    return new_node;
}

// --- Register Management ---
static int current_reg = 0;
#define NUM_TEMP_REGS 8

static char* next_reg_str() {
    if (current_reg >= NUM_TEMP_REGS) current_reg = 0;
    char *reg = malloc(4);
    sprintf(reg, "$t%d", current_reg++);
    return reg;
}

static char* get_reg_for_addr(Address addr, FILE *out) {
    char* reg = next_reg_str();
    if (addr.type == ADDR_CONST) {
        fprintf(out, "\tli %s, %d\n", reg, addr.content.value);
    } else {
        if (addr.content.name[0] == 't') {
            int temp_num = atoi(addr.content.name + 1);
            free(reg);
            if (temp_map[temp_num]) {
                return strdup(temp_map[temp_num]);
            } else {
                // Fallback: This temporary's value was not in our map
                // (This can happen if the TAC is not in SSA form)
                // We must load it from its "spill" slot (which we assume is its name)
                fprintf(out, "\tlw %s, %s\n", reg, addr.content.name);
                return reg;
            }
        } else {
            fprintf(out, "\tlw %s, %s\n", reg, addr.content.name);
        }
    }
    return reg;
}

// --- Main Code Generation Logic ---
void generate_mips(TACInstruction *head, FILE *output_file) {
    fprintf(output_file, "# COMPILER FINAL VERSION - GENERATED MIPS\n\n");

    VarList *vars = NULL;
    for (TACInstruction *p = head; p != NULL; p = p->next) {
        if (p->result.type == ADDR_VAR) vars = add_user_var(vars, p->result.content.name);
        if (p->arg1.type == ADDR_VAR)   vars = add_user_var(vars, p->arg1.content.name);
        if (p->arg2.type == ADDR_VAR)   vars = add_user_var(vars, p->arg2.content.name);
    }

    fprintf(output_file, ".data\n");
    for (VarList *p = vars; p != NULL; p = p->next) {
        fprintf(output_file, "%s: .word 0\n", p->name);
    }
    while (vars) { VarList *temp = vars; vars = vars->next; free(temp->name); free(temp); }

    fprintf(output_file, "\n.text\n.globl main\nmain:\n");

    for (int i = 0; i < MAX_TEMPS; ++i) temp_map[i] = NULL;
    current_reg = 0;

    TACInstruction *current = head;
    while (current) {
        switch (current->op) {
            case OP_ASSIGN: {
                char* reg1 = get_reg_for_addr(current->arg1, output_file);
                if (current->result.content.name[0] == 't') {
                    int temp_num = atoi(current->result.content.name + 1);
                    if (temp_map[temp_num]) free(temp_map[temp_num]);
                    temp_map[temp_num] = strdup(reg1);
                } else {
                    fprintf(output_file, "\tsw %s, %s\n", reg1, current->result.content.name);
                }
                free(reg1);
                break;
            }
            case OP_ADD: case OP_SUB: case OP_MUL: case OP_DIV: case OP_MOD: {
                char* reg1 = get_reg_for_addr(current->arg1, output_file);
                char* reg2 = get_reg_for_addr(current->arg2, output_file);
                char* reg3 = next_reg_str();
                const char* op_str = (current->op == OP_ADD) ? "add" :
                                     (current->op == OP_SUB) ? "sub" :
                                     (current->op == OP_MUL) ? "mul" :
                                     (current->op == OP_DIV) ? "div" : "rem"; // MIPS uses 'rem' for modulo
                fprintf(output_file, "\t%s %s, %s, %s\n", op_str, reg3, reg1, reg2);
                if (current->result.content.name[0] == 't') {
                    int temp_num = atoi(current->result.content.name + 1);
                    if (temp_map[temp_num]) free(temp_map[temp_num]);
                    temp_map[temp_num] = strdup(reg3);
                } else {
                    fprintf(output_file, "\tsw %s, %s\n", reg3, current->result.content.name);
                }
                free(reg1); free(reg2); free(reg3);
                break;
            }
            case OP_LT: {
                // Get registers for the two arguments
                char* reg1 = get_reg_for_addr(current->arg1, output_file); // e.g., $t0
                char* reg2 = get_reg_for_addr(current->arg2, output_file); // e.g., $t1
                // Get a new register for the result
                char* reg3 = next_reg_str();                                // e.g., $t2

                // Emit the "Set on Less Than" instruction
                // This puts 1 in reg3 if reg1 < reg2, and 0 otherwise
                fprintf(output_file, "\tslt %s, %s, %s\n", reg3, reg1, reg2);

                // Store the result (1 or 0) into the destination
                if (current->result.content.name[0] == 't') {
                    int temp_num = atoi(current->result.content.name + 1);
                    if (temp_map[temp_num]) free(temp_map[temp_num]);
                    temp_map[temp_num] = strdup(reg3);
                } else {
                    fprintf(output_file, "\tsw %s, %s\n", reg3, current->result.content.name);
                }
                free(reg1); free(reg2); free(reg3);
                break;
            }
            case OP_GT:
            case OP_EQ: {
                char* reg1 = get_reg_for_addr(current->arg1, output_file);
                char* reg2 = get_reg_for_addr(current->arg2, output_file);
                char* reg3 = next_reg_str();
                const char* op_str = (current->op == OP_LT) ? "slt" : // MIPS Set-on-Less-Than
                                     (current->op == OP_GT) ? "sgt" : // MIPS Set-on-Greater-Than
                                     (current->op == OP_EQ) ? "seq" : "slt"; // MIPS Set-on-Equal
                
                fprintf(output_file, "\t%s %s, %s, %s\n", op_str, reg3, reg1, reg2);

                if (current->result.content.name[0] == 't') {
                    int temp_num = atoi(current->result.content.name + 1);
                    if (temp_map[temp_num]) free(temp_map[temp_num]);
                    temp_map[temp_num] = strdup(reg3);
                } else {
                    fprintf(output_file, "\tsw %s, %s\n", reg3, current->result.content.name);
                }
                free(reg1); free(reg2); free(reg3);
                break;
            }

            case OP_PRINT: {
                char* reg1 = get_reg_for_addr(current->arg1, output_file);
                fprintf(output_file, "\tmove $a0, %s\n", reg1);
                fprintf(output_file, "\tli $v0, 1\n\tsyscall\n");
                fprintf(output_file, "\tli $a0, 10\n\tli $v0, 11\n\tsyscall\n");
                free(reg1);
                break;
            }
            case OP_LABEL: {
                fprintf(output_file, "%s:\n", current->result.content.name);
                break;
            }
            case OP_IFZ: {
                char* reg1 = get_reg_for_addr(current->arg1, output_file);
                fprintf(output_file, "\tbeqz %s, %s\n", reg1, current->result.content.name);
                free(reg1);
                break;
            }
            case OP_GOTO: {
                // *** THIS IS THE FIX for Bug #2 ***
                fprintf(output_file, "\tj %s\n", current->result.content.name);
                break;
            }
            default: break;
        }
        current = current->next;
    }

    for (int i = 0; i < MAX_TEMPS; ++i) if(temp_map[i]) free(temp_map[i]);
    fprintf(output_file, "\n\t# Exit program\n\tli $v0, 10\n\tsyscall\n");
}


