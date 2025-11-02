#include <stdio.h>
#include <string.h>
#include <stdlib.h> // For strdup
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"
#include "optimizer.h"      // The C-based constant folder
#include "codegen.h"
#include "tac_serializer.h"
#include "llm_helper.h"     // <-- Our HTTP client

// External declarations for Flex/Bison
extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;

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
        fprintf(stderr, "Usage: %s <input_file> [--no-llm]\n", argv[0]);
        return 1;
    }

    // --- New: Argument Parsing ---
    const char* input_filename = NULL;
    int use_llm_optimizer = 1; // Default to ON (true)

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--no-llm") == 0) {
            use_llm_optimizer = 0; // User wants to use the C-based optimizer
        } else if (argv[i][0] == '-') {
            fprintf(stderr, "Unknown flag: %s\n", argv[i]);
            return 1;
        } else {
            if (input_filename != NULL) {
                fprintf(stderr, "Error: Multiple input files specified.\n");
                return 1;
            }
            input_filename = argv[i];
        }
    }

    if (input_filename == NULL) {
        fprintf(stderr, "Error: No input file specified.\n");
        return 1;
    }
    // --- End Argument Parsing ---


    FILE *input_file = fopen(input_filename, "r");
    if (!input_file) {
        perror(input_filename);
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
    serialize_tac_to_file(ir_code, "results/unoptimized_TAC.txt");

    
    // --- New: Interchangeable Optimization Phase ---
    TACInstruction *final_tac_list = NULL;
    TACInstruction *optimized_tac_list = NULL; // Will only be set if LLM succeeds

    if (use_llm_optimizer) {
        // === Phase 3.5: LLM Optimization ===
        printf("--- Phase 3.5: LLM Optimization ---\n");
        printf("Calling LLM optimizer server...\n");
        
        optimized_tac_list = llm_optimize_tac(ir_code); // Returns new list or NULL
        
        if (optimized_tac_list == NULL) {
            printf("[Notice] LLM optimization failed or was rejected. Using original IR.\n");
            final_tac_list = ir_code; // Fallback to original
        } else {
            printf("Successfully using optimized TAC.\n");
            final_tac_list = optimized_tac_list; // Use the new list
        }
    } else {
        // === Phase 4: C-Based Optimization ===
        printf("--- Phase 4: C-Based Optimization ---\n");
        printf("Running C-based optimizer (Constant Folding, DCE, etc.)...\n");
        
        // Note: optimize_ir modifies the list in-place
        optimize_ir(&ir_code); 
        
        printf("C-based optimization complete.\n");
        final_tac_list = ir_code; // The final list is the modified original
    }
    // --- End Optimization Phase ---


    // --- Phase 5: MIPS Code Generation ---
    printf("--- Phase 5: Code Generation ---\n");
    char* output_filename = create_output_filename(input_filename);
    FILE* output_file = fopen(output_filename, "w");
    if (!output_file) {
        perror("Could not open output file");
        free_ast(ast_root);
        free_ir(ir_code);
        if (optimized_tac_list) free_ir(optimized_tac_list);
        free(output_filename);
        return 1;
    }

    // We generate MIPS from the final (potentially optimized) TAC
    generate_mips(final_tac_list, output_file);
    fclose(output_file);
    printf("MIPS assembly generated in: %s\n", output_filename);
    
    // --- Final Cleanup ---
    free_ast(ast_root);
    
    // This cleanup logic now works for both cases:
    // 1. LLM succeeded: optimized_tac_list is a new pointer. We free both lists.
    // 2. LLM failed: optimized_tac_list is NULL. We free only ir_code.
    // 3. C-based opt: optimized_tac_list is NULL. We free only ir_code.
    if (optimized_tac_list != NULL) {
        free_ir(ir_code); // Free the original
        free_ir(optimized_tac_list); // Free the new one
    } else {
        free_ir(ir_code); // Free the only list we have
    }
    
    free(output_filename);
    fclose(input_file);

    printf("\nCompilation successful!\n");
    return 0;
}

