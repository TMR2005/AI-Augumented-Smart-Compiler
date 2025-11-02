#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"
#include "optimizer.h"          // <-- Our FAST, SAFE C-optimizer
#include "pressure_analyzer.h"  // <-- Our NEW analyzer
#include "llm_helper.h"         // <-- Our SLOW, SMART AI-optimizer
#include "codegen.h"
#include "tac_serializer.h"

// External declarations for Flex/Bison
extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;

// Helper function to create an output filename (e.g., test.mc -> test.s)
char* create_output_filename(const char* input_filename) {
    char* output_filename = strdup(input_filename);
    char* dot = strrchr(output_filename, '.');
    if (dot) {
        strcpy(dot, ".s");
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

    const char* input_filename = argv[1];
    FILE *input_file = fopen(input_filename, "r");
    if (!input_file) {
        perror(input_filename);
        return 1;
    }

    yyin = input_file;

    // --- Phase 1 & 2: Parsing & Semantics ---
    printf("--- Phase 1: Parsing ---\n");
    if (yyparse() != 0) { fprintf(stderr, "Parsing failed.\n"); return 1; }
    printf("Parsing complete. AST created.\n");

    printf("--- Phase 2: Semantic Analysis ---\n");
    if (analyze_semantics(ast_root) > 0) { fprintf(stderr, "Compilation failed due to semantic errors.\n"); free_ast(ast_root); return 1; }
    printf("Semantic analysis passed.\n");
    
    // --- Phase 3: IR Generation ---
    printf("--- Phase 3: IR Generation ---\n");
    TACInstruction *ir_code = generate_ir(ast_root);
    printf("Initial IR generated.\n");
    serialize_tac_to_file(ir_code, "results/unoptimized_TAC.txt");
    
    // --- Phase 4: HYBRID OPTIMIZATION ---
    printf("--- Phase 4: Hybrid Optimization ---\n");
    
    // 1. ALWAYS run the fast, safe C-based optimizations
    printf("Running C-based optimizations (Folding, Algebra, DCE...)\n");
    optimize_ir(&ir_code); // This runs all our C-based passes
    
    // 2. Analyze the result
    int pressure = analyze_max_register_pressure(ir_code);
    printf("Max register pressure after C-optimizations: %d\n", pressure);

    TACInstruction *final_tac_list = ir_code;
    TACInstruction *optimized_tac_list = NULL;

    // 3. ONLY call the AI if we have a problem (pressure > 8 MIPS temp regs)
    if (pressure > 8) {
        printf("[Notice] Register pressure is high! Calling LLM to rewrite IR...\n");
        
        optimized_tac_list = llm_optimize_tac(ir_code); // Call the server
        
        if (optimized_tac_list == NULL) {
            printf("[Notice] LLM optimization failed/rejected. Using C-optimized IR.\n");
        } else {
            printf("Successfully using LLM-optimized TAC.\n");
            final_tac_list = optimized_tac_list; // Use the new list
        }
    } else {
        printf("Register pressure is low. Skipping LLM call.\n");
    }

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

    generate_mips(final_tac_list, output_file);
    fclose(output_file);
    printf("MIPS assembly generated in: %s\n", output_filename);
    
    // --- Final Cleanup ---
    free_ast(ast_root);
    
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