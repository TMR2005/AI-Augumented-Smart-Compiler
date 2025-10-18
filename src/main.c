#include <stdio.h>
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"

// External declarations for Flex/Bison
extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;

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
    printf("--- Parsing ---\n");
    if (yyparse() != 0) {
        fprintf(stderr, "Parsing failed.\n");
        return 1;
    }
    printf("Parsing complete. AST created.\n");
    // Optional: Print the AST to debug
    // print_ast(ast_root, 0);


    // --- Phase 2: Semantic Analysis ---
    int semantic_errors = analyze_semantics(ast_root);
    if (semantic_errors > 0) {
        fprintf(stderr, "Compilation failed due to semantic errors.\n");
        free_ast(ast_root);
        return 1;
    }
    
    // --- Phase 3: Intermediate Representation (IR) Generation ---
    printf("\n--- Intermediate Representation (TAC) ---\n");
    TACInstruction *ir_code = generate_ir(ast_root);
    if (ir_code) {
        print_ir(ir_code);
        free_ir(ir_code); // Clean up the IR code
    } else {
        printf("No IR code was generated.\n");
    }
    printf("-----------------------------------------\n");


    // --- Final Cleanup ---
    free_ast(ast_root);
    fclose(input_file);

    printf("\nCompilation successful!\n");
    return 0;
}