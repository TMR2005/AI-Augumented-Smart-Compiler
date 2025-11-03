// main.c
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"
#include "optimizer.h"
#include "pressure_analyzer.h"
#include "llm_helper.h" // <-- Now includes our new function
#include "codegen.h"
#include "tac_serializer.h"

// External declarations for Flex/Bison
extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;
extern int yylineno; // Get line number from Flex
extern char* yytext; // Get the problematic token from Flex

// --- NEW: Globals to store error details ---
int g_parse_error_line = 0;
char g_parse_error_token[128] = {0};
char g_parse_error_message[256] = {0};

// --- Custom yyerror function (now lives in minic.y) ---
// void yyerror(const char *s) { ... }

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
  
  // --- ROBUST FILE CHECK ---
  // Check if file is empty
  int first_char = fgetc(input_file);
  if (first_char == EOF) {
      fprintf(stderr, "Error: The source file is empty.\n");
      fclose(input_file);
      return 1;
  }
  // Put the character back so the lexer can read it
  ungetc(first_char, input_file);
  // --- END FILE CHECK ---

 yyin = input_file;

 // --- Phase 1 & 2: Parsing & Semantics ---
 printf("--- Phase 1: Parsing ---\n");

 // --- MODIFIED ERROR HANDLING ---
 if (yyparse() != 0) {
  fprintf(stderr, "\n----------------------------------------\n");
  fprintf(stderr, "Parsing failed.\n");
  
    // --- START OF FIX ---
  // 1. Comment out the AI call to disable it
    /*
  char* explanation = llm_analyze_error(
   g_parse_error_line, 
   g_parse_error_message, // "syntax error"
   g_parse_error_token  // e.g., "}" or "my_var"
  );
    */
    
    // 2. Set explanation to NULL to force the fallback message
    char* explanation = NULL;
    // --- END OF FIX ---

  if (explanation) {
   fprintf(stderr, "AI Analysis: %s\n", explanation);
   free(explanation); // Free the string returned from the helper
  } else {
      // This 'else' block will now run every time, skipping the AI call
   fprintf(stderr, "Error on line %d near token '%s': %s\n", 
    g_parse_error_line, 
    g_parse_error_token, 
     g_parse_error_message);
  }
  fprintf(stderr, "----------------------------------------\n");
  fclose(input_file);
  return 1; 
 }
 // --- END MODIFICATION ---

 printf("Parsing complete. AST created.\n");

  // (The rest of your main.c file is unchanged)
 printf("--- Phase 2: Semantic Analysis ---\n");
 if (analyze_semantics(ast_root) > 0) { 
  fprintf(stderr, "Compilation failed due to semantic errors.\n"); 
  free_ast(ast_root); 
  fclose(input_file);
  return 1; 
 }
 printf("Semantic analysis passed.\n");
 
 // --- Phase 3: IR Generation ---
 printf("--- Phase 3: IR Generation ---\n");
 TACInstruction *ir_code = generate_ir(ast_root);
 printf("Initial IR generated.\n");
 serialize_tac_to_file(ir_code, "results/unoptimized_TAC.txt");
 
 // --- Phase 4: HYBRID OPTIMIZATION ---
 printf("--- Phase 4: Hybrid Optimization ---\n");
 
 printf("Running C-based optimizations (Folding, Algebra, DCE...)\n");
 optimize_ir(&ir_code);
 
 int pressure = analyze_max_register_pressure(ir_code);
 printf("Max register pressure after C-optimizations: %d\n", pressure);

 TACInstruction *final_tac_list = ir_code;
 TACInstruction *optimized_tac_list = NULL;

 if (pressure > 8) {
  printf("[Notice] Register pressure is high! Calling LLM to rewrite IR...\n");
  optimized_tac_list = llm_optimize_tac(ir_code);
  
  if (optimized_tac_list == NULL) {
   printf("[Notice] LLM optimization failed/rejected. Using C-optimized IR.\n");
  } else {
   printf("Successfully using LLM-optimized TAC.\n");
   final_tac_list = optimized_tac_list;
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
  fclose(input_file);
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