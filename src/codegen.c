#include "codegen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// --- Data Structures for Smarter Code Generation ---
typedef struct VarList {
    char *name;
    struct VarList *next;
} VarList;

// --- Register Management ---
#define NUM_TEMP_REGS 8
#define MAX_TEMPS 100

// temp_map: Tracks which register (e.g., "$t3") holds which temp var (e.g., "t5")
// We store the var name ("t5") at the register's index (3).
static char* temp_register_map[NUM_TEMP_REGS]; // e.g., temp_register_map[3] = "t5"

// var_map: Tracks which temp var (e.g., "t5") is in which register (e.g., "$t3")
// We store the register name ("$t3") at the var's index (5).
static char* var_map[MAX_TEMPS]; // e.g., var_map[5] = "$t3"

// Helper to convert an address to a string (for the AI prompt)
static void address_to_string(char* buffer, Address addr) {
    if (addr.type == ADDR_VAR) strcpy(buffer, addr.content.name);
    else if (addr.type == ADDR_CONST) sprintf(buffer, "%d", addr.content.value);
    else strcpy(buffer, "");
}

// Helper to serialize the next N instructions for the AI
static void serialize_upcoming_tac(TACInstruction *instr, char* buffer, int n) {
    buffer[0] = '\0';
    char line_buffer[256], res_buf[64], arg1_buf[64], arg2_buf[64];
    for (int i = 0; i < n && instr != NULL; i++, instr = instr->next) {
        address_to_string(res_buf, instr->result);
        address_to_string(arg1_buf, instr->arg1);
        address_to_string(arg2_buf, instr->arg2);

        switch (instr->op) {
            case OP_ASSIGN: sprintf(line_buffer, "%s = %s\\n", res_buf, arg1_buf); break;
            case OP_ADD: sprintf(line_buffer, "%s = %s + %s\\n", res_buf, arg1_buf, arg2_buf); break;
            case OP_SUB: sprintf(line_buffer, "%s = %s - %s\\n", res_buf, arg1_buf, arg2_buf); break;
            case OP_MUL: sprintf(line_buffer, "%s = %s * %s\\n", res_buf, arg1_buf, arg2_buf); break;
            case OP_DIV: sprintf(line_buffer, "%s = %s / %s\\n", res_buf, arg1_buf, arg2_buf); break;
            case OP_MOD: sprintf(line_buffer, "%s = %s %% %s\\n", res_buf, arg1_buf, arg2_buf); break;
            case OP_GOTO: sprintf(line_buffer, "GOTO %s\\n", res_buf); break;
            case OP_IFZ: sprintf(line_buffer, "IFZ %s GOTO %s\\n", arg1_buf, res_buf); break;
            case OP_LABEL: sprintf(line_buffer, "%s:\\n", res_buf); break;
            case OP_PRINT: sprintf(line_buffer, "PRINT %s\\n", arg1_buf); break;
            default: strcpy(line_buffer, ""); break;
        }
        strcat(buffer, line_buffer);
    }
}

// --- NEW AI-DRIVEN REGISTER ALLOCATOR ---
static char* get_free_register(TACInstruction *upcoming_instr, FILE *out) {
    // 1. Try to find an empty register
    for (int i = 0; i < NUM_TEMP_REGS; i++) {
        if (temp_register_map[i] == NULL) {
            char* reg_name = (char*)malloc(4);
            sprintf(reg_name, "$t%d", i);
            return reg_name;
        }
    }

    // 2. No free registers. We must spill. Call the AI!
    printf("    [CodeGen: Register file full. Calling AI Spill Agent...]\n");
    char map_str[1024] = {0};
    char tac_str[2048] = {0};
    char command[4096];
    char ai_response[16] = {0};

    // Serialize the current register map
    for (int i = 0; i < NUM_TEMP_REGS; i++) {
        char reg_buf[64];
        sprintf(reg_buf, "$t%d = %s\\n", i, temp_register_map[i]);
        strcat(map_str, reg_buf);
    }

    // Serialize the upcoming TAC instructions
    serialize_upcoming_tac(upcoming_instr, tac_str, 10); // Look ahead 10 instructions

    // Call the AI Spiller agent
    sprintf(command, "python3 llm_spiller.py \"%s\" \"%s\"", map_str, tac_str);
    FILE* pipe = popen(command, "r");
    if (!pipe) {
        perror("popen failed to run AI spiller");
        return "$t0"; // Fallback
    }
    fread(ai_response, sizeof(char), sizeof(ai_response) - 1, pipe);
    pclose(pipe);

    // 3. Process the AI's decision
    char* reg_to_spill = strdup(ai_response); // e.g., "$t3"
    int reg_index = atoi(reg_to_spill + 2); // e.g., 3
    char* var_to_evict = temp_register_map[reg_index]; // e.g., "t5"

    printf("    [CodeGen: AI decided to spill %s (which held %s)]\n", reg_to_spill, var_to_evict);
    
    // --- THIS IS THE SPILL ---
    // A real compiler would save to the stack, e.g.:
    // fprintf(out, "\tsw %s, -4($sp)\n", reg_to_spill);
    // For this project, we just "evict" the variable from our map.
    
    // Update our maps to reflect the eviction
    if (var_to_evict) {
        int var_index = atoi(var_to_evict + 1);
        var_map[var_index] = NULL;
    }
    temp_register_map[reg_index] = NULL;
    
    return reg_to_spill;
}

// --- Heavily modified register retrieval function ---
static char* get_reg_for_addr(Address addr, TACInstruction *instr, FILE *out) {
    if (addr.type == ADDR_CONST) {
        char* reg = get_free_register(instr, out);
        fprintf(out, "\tli %s, %d\n", reg, addr.content.value);
        return reg;
    }
    
    // It's a variable
    if (addr.content.name[0] == 't') {
        // It's a temporary variable (e.g., "t5")
        int temp_num = atoi(addr.content.name + 1);
        
        // Is it already in a register?
        if (var_map[temp_num] != NULL) {
            return strdup(var_map[temp_num]); // Yes! Reuse it.
        }
        
        // No, it's not in a register. We must load it.
        // We need a new free register to load it into.
        char* reg = get_free_register(instr, out);
        
        // --- THIS IS THE RELOAD ---
        // A real compiler would load it from the stack, e.g.:
        // fprintf(out, "\tlw %s, -4($sp)\n", reg);
        
        // For this project, we assume it's a "live-in" or just
        // an uninitialized temp, so we just assign the register.
        
        // Update maps:
        var_map[temp_num] = strdup(reg);
        temp_register_map[atoi(reg+2)] = strdup(addr.content.name);
        return reg;
        
    } else {
        // It's a user variable (e.g., "a")
        // User variables always live in memory.
        char* reg = get_free_register(instr, out);
        fprintf(out, "\tlw %s, %s\n", reg, addr.content.name);
        return reg;
    }
}

// --- Data section helper ---
static VarList* add_user_var(VarList *head, const char* name) {
    if (!name || (name[0] == 't' || name[0] == 'L')) return head; // Ignore temps and labels
    for (VarList *p = head; p != NULL; p = p->next) {
        if (strcmp(p->name, name) == 0) return head;
    }
    VarList *new_node = (VarList*)malloc(sizeof(VarList));
    new_node->name = strdup(name);
    new_node->next = head;
    return new_node;
}


// --- Main Code Generation Logic ---
void generate_mips(TACInstruction *head, FILE *output_file) {
    fprintf(output_file, "# AI-Assisted MIPS Generation\n\n");

    // 1. Find all user variables
    VarList *vars = NULL;
    for (TACInstruction *p = head; p != NULL; p = p->next) {
        if (p->result.type == ADDR_VAR) vars = add_user_var(vars, p->result.content.name);
        if (p->arg1.type == ADDR_VAR)   vars = add_user_var(vars, p->arg1.content.name);
        if (p->arg2.type == ADDR_VAR)   vars = add_user_var(vars, p->arg2.content.name);
    }

    // 2. Generate .data section
    fprintf(output_file, ".data\n");
    for (VarList *p = vars; p != NULL; p = p->next) {
        fprintf(output_file, "%s: .word 0\n", p->name);
    }
    while (vars) { VarList *temp = vars; vars = vars->next; free(temp->name); free(temp); }

    // 3. Generate .text section
    fprintf(output_file, "\n.text\n.globl main\nmain:\n");

    // Initialize register maps
    for (int i = 0; i < NUM_TEMP_REGS; ++i) temp_register_map[i] = NULL;
    for (int i = 0; i < MAX_TEMPS; ++i) var_map[i] = NULL;

    // 4. Translate TAC instructions
    TACInstruction *current = head;
    while (current) {
        switch (current->op) {
            case OP_ASSIGN: {
                char* reg1 = get_reg_for_addr(current->arg1, current, output_file);
                
                if (current->result.content.name[0] == 't') {
                    // Assigning to a temp var, e.g., t1 = 5
                    int temp_num = atoi(current->result.content.name + 1);
                    // Update maps
                    if (var_map[temp_num]) free(var_map[temp_num]);
                    var_map[temp_num] = strdup(reg1);
                    temp_register_map[atoi(reg1+2)] = strdup(current->result.content.name);
                } else {
                    // Assigning to a user var, e.g., a = t1
                    fprintf(output_file, "\tsw %s, %s\n", reg1, current->result.content.name);
                    free(reg1); // This register is now free
                }
                break;
            }
            case OP_ADD: case OP_SUB: case OP_MUL: case OP_DIV: case OP_MOD: {
                char* reg1 = get_reg_for_addr(current->arg1, current, output_file);
                char* reg2 = get_reg_for_addr(current->arg2, current, output_file);
                char* reg3 = get_free_register(current, output_file); // Get a new register for the result

                const char* op_str;
                if (current->op == OP_ADD) op_str = "add";
                else if (current->op == OP_SUB) op_str = "sub";
                else if (current->op == OP_MUL) op_str = "mul";
                else if (current->op == OP_DIV) op_str = "div";
                else op_str = "rem"; // OP_MOD
                
                fprintf(output_file, "\t%s %s, %s, %s\n", op_str, reg3, reg1, reg2);

                // The result is in reg3. Update maps.
                int temp_num = atoi(current->result.content.name + 1);
                if (var_map[temp_num]) free(var_map[temp_num]);
                var_map[temp_num] = strdup(reg3);
                temp_register_map[atoi(reg3+2)] = strdup(current->result.content.name);

                free(reg1); free(reg2);
                break;
            }
            case OP_PRINT: {
                char* reg1 = get_reg_for_addr(current->arg1, current, output_file);
                fprintf(output_file, "\tmove $a0, %s\n", reg1);
                fprintf(output_file, "\tli $v0, 1\n\tsyscall\n");
                fprintf(output_file, "\tli $a0, 10\n\tli $v0, 11\n\tsyscall\n");
                free(reg1);
                break;
            }
            case OP_LABEL:
                fprintf(output_file, "%s:\n", current->result.content.name);
                break;
            case OP_IFZ: {
                char* reg1 = get_reg_for_addr(current->arg1, current, output_file);
                fprintf(output_file, "\tbeqz %s, %s\n", reg1, current->result.content.name);
                free(reg1);
                break;
            }
            case OP_GOTO:
                fprintf(output_file, "\tj %s\n", current->result.content.name);
                break;
            default: break;
        }
        current = current->next;
    }

    // 5. Clean up maps and add exit syscall
    for (int i = 0; i < MAX_TEMPS; ++i) if(var_map[i]) free(var_map[i]);
    fprintf(output_file, "\n\t# Exit program\n\tli $v0, 10\n\tsyscall\n");
}