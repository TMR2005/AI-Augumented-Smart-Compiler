#include <stdio.h>
#include <stdlib.h> // For popen, pclose, malloc, free
#include <string.h>
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"
#include "optimizer.h"
#include "codegen.h"

// External declarations for Flex/Bison
extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;

// --- Helper function to convert a single TAC Address to a string ---
void address_to_string(char* buffer, Address addr) {
    if (addr.type == ADDR_EMPTY) {
        strcpy(buffer, "");
    } else if (addr.type == ADDR_VAR) {
        strcpy(buffer, addr.content.name);
    } else if (addr.type == ADDR_CONST) {
        sprintf(buffer, "%d", addr.content.value);
    }
}

// --- Helper function to convert the entire IR linked list to a single string ---
char* ir_to_string(TACInstruction *head) {
    // Allocate a large buffer for the string.
    char* ir_string = (char*)malloc(8192);
    if (!ir_string) {
        perror("Failed to allocate memory for IR string");
        return NULL;
    }
    ir_string[0] = '\0'; // Start with an empty string

    char line_buffer[256];
    char res_buf[64], arg1_buf[64], arg2_buf[64];

    TACInstruction *current = head;
    while (current) {
        address_to_string(res_buf, current->result);
        address_to_string(arg1_buf, current->arg1);
        address_to_string(arg2_buf, current->arg2);

        switch (current->op) {
            case OP_ASSIGN:
                sprintf(line_buffer, "%s = %s\n", res_buf, arg1_buf);
                break;
            case OP_ADD:
                sprintf(line_buffer, "%s = %s + %s\n", res_buf, arg1_buf, arg2_buf);
                break;
            case OP_SUB:
                sprintf(line_buffer, "%s = %s - %s\n", res_buf, arg1_buf, arg2_buf);
                break;
            case OP_MUL:
                 sprintf(line_buffer, "%s = %s * %s\n", res_buf, arg1_buf, arg2_buf);
                 break;
            case OP_DIV:
                 sprintf(line_buffer, "%s = %s / %s\n", res_buf, arg1_buf, arg2_buf);
                 break;
            case OP_MOD: // Added OP_MOD
                 sprintf(line_buffer, "%s = %s %% %s\n", res_buf, arg1_buf, arg2_buf);
                 break;
            case OP_GOTO:
                sprintf(line_buffer, "GOTO %s\n", res_buf);
                break;
            case OP_IFZ:
                sprintf(line_buffer, "IFZ %s GOTO %s\n", arg1_buf, res_buf);
                break;
            case OP_LABEL:
                sprintf(line_buffer, "%s:\n", res_buf);
                break;
            case OP_PRINT:
                 sprintf(line_buffer, "PRINT %s\n", arg1_buf);
                 break;
            default:
                strcpy(line_buffer, "\n"); // Handle unknown ops
                break;
        }
        strcat(ir_string, line_buffer);
        current = current->next; // Fixed pointer bug
    }
    
    // Remove the final newline character
    if (strlen(ir_string) > 0) {
        size_t len = strlen(ir_string);
        if (ir_string[len - 1] == '\n') {
            ir_string[len - 1] = '\0';
        }
    }
    return ir_string;
}


// Helper function to create an output filename (e.g., test.mc -> test.s)
char* create_output_filename(const char* input_filename) {
    char* output_filename = strdup(input_filename);
    char* dot = strrchr(output_filename, '.');
    if (dot) {
        strcpy(dot, ".s"); // .s is the standard extension for assembly files
    } else {
        strcat(output_filename, ".s");
    }
    return output_filename;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <input_file>\n", argv[0]);
        return 1;
    }

    FILE *input_file = fopen(argv[1], "r");
    if (!input_file) {
        perror(argv[1]);
        return 1;
    }

    yyin = input_file;

    // --- Phase 1: Parsing ---
    printf("--- Phase 1: Parsing ---\n");
    if (yyparse() != 0) {
        fprintf(stderr, "Parsing failed.\n");
        return 1;
    }
    printf("Parsing complete. AST created.\n");

    // --- Phase 2: Semantic Analysis ---
    printf("--- Phase 2: Semantic Analysis ---\n");
    int semantic_errors = analyze_semantics(ast_root);
    if (semantic_errors > 0) {
        fprintf(stderr, "Compilation failed due to semantic errors.\n");
        free_ast(ast_root);
        return 1;
    }
    printf("Semantic analysis passed.\n");
    
    // --- Phase 3: IR Generation ---
    printf("--- Phase 3: IR Generation ---\n");
    TACInstruction *ir_code = generate_ir(ast_root);
    printf("Initial IR generated.\n");

    // --- Phase 4: AI-GUIDED Optimization ---
    printf("--- Phase 4: AI-GUIDED Optimization ---\n");
    
    char* tac_string = ir_to_string(ir_code); // This is the "Original" code
    if (tac_string) {
        char command[16384]; // Large buffer
        char optimized_buffer[8192] = {0}; // To store the "Optimized" code

        // 1. Call the AI Optimizer
        sprintf(command, "python3 llm_optimizer.py \"%s\"", tac_string);
        
        FILE* opt_pipe = popen(command, "r");
        if (!opt_pipe) {
            perror("popen failed to run AI optimizer");
        } else {
            fread(optimized_buffer, sizeof(char), sizeof(optimized_buffer) - 1, opt_pipe);
            pclose(opt_pipe);
        }
        
        if (strlen(optimized_buffer) > 0) {
            printf("--- LLM Optimized IR Received ---\n%s\n-------------------------------\n", optimized_buffer);

            // --- Phase 4.5: NEW AI VALIDATION STEP ---
            printf("--- Phase 4.5: AI Validation ---\n");
            char validation_command[24576]; // Buffer for both code strings
            char validation_buffer[256] = {0};

            // 2. Call the AI Validator, passing BOTH code strings
            sprintf(validation_command, "python3 llm_validator.py \"%s\" \"%s\"", tac_string, optimized_buffer);
            
            FILE* val_pipe = popen(validation_command, "r");
            if (!val_pipe) {
                perror("popen failed to run AI validator");
            } else {
                fread(validation_buffer, sizeof(char), sizeof(validation_buffer) - 1, val_pipe);
                pclose(val_pipe);
            }

            printf("AI Validator Result: %s\n", strlen(validation_buffer) > 0 ? validation_buffer : "No response");
            // If result is "INVALID", you could choose to not use the optimized code.
            // For now, we continue to C-based optimization.

        } else {
            printf("LLM Optimizer returned no output. Skipping validation.\n");
        }
        
        free(tac_string);
    }
    
    // Run the simple C-based optimizer as a fallback/default
    optimize_ir(ir_code);
    printf("C-based constant folding complete.\n");

    // --- Phase 5: MIPS Code Generation ---
    printf("--- Phase 5: Code Generation ---\n");
    char* output_filename = create_output_filename(argv[1]);
    FILE* output_file = fopen(output_filename, "w");
    if (!output_file) {
        perror("Could not open output file");
        free_ast(ast_root);
        free_ir(ir_code);
        free(output_filename);
        return 1;
    }

    // This generates MIPS from the C-optimized ir_code
    generate_mips(ir_code, output_file);
    fclose(output_file);
    printf("MIPS assembly generated in: %s\n", output_filename);
    
    // --- Final Cleanup ---
    free_ast(ast_root);
    free_ir(ir_code);
    free(output_filename);
    fclose(input_file);

    printf("\nCompilation successful!\n");
    return 0;
}