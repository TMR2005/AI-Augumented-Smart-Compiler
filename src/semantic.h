#ifndef SEMANTIC_H
#define SEMANTIC_H

#include "ast.h"

// --- Symbol Table Structures ---

// A single entry in the symbol table
typedef struct Symbol {
    char *name;          // Variable name
    // We would add type information here in a more complex language
    struct Symbol *next; // Pointer to the next symbol in the list
} Symbol;

// The symbol table itself (a simple linked list for now)
typedef struct SymbolTable {
    Symbol *head;
} SymbolTable;


// --- Function Prototypes ---

// Creates and initializes a new symbol table
SymbolTable* create_symbol_table();

// Frees all memory associated with the symbol table
void free_symbol_table(SymbolTable *table);

// Adds a new symbol to the table. Returns 0 on success, 1 on failure (e.g., redeclaration).
int add_symbol(SymbolTable *table, const char *name);

// Looks up a symbol in the table. Returns the symbol if found, NULL otherwise.
Symbol* lookup_symbol(SymbolTable *table, const char *name);

// The main entry point for semantic analysis.
// Traverses the AST, builds the symbol table, and checks for errors.
// Returns 0 if no errors are found, >0 otherwise.
int analyze_semantics(ASTNode *root);


#endif // SEMANTIC_H

