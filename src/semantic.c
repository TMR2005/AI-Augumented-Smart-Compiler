#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "semantic.h"
#include "ast.h" 

// --- Private Helper Function for Traversal ---
static int traverse_and_analyze(ASTNode *node, SymbolTable *table);


// --- Symbol Table Functions ---

SymbolTable* create_symbol_table() {
    SymbolTable *table = (SymbolTable*) malloc(sizeof(SymbolTable));
    if (!table) {
        perror("Failed to allocate symbol table");
        exit(EXIT_FAILURE);
    }
    table->head = NULL;
    return table;   
}

void free_symbol_table(SymbolTable *table) {
    if (!table) return;
    Symbol *current = table->head;
    while (current != NULL) {
        Symbol *temp = current;
        current = current->next;
        free(temp->name); // Free the duplicated string
        free(temp);       // Free the symbol node
    }
    free(table);
}

int add_symbol(SymbolTable *table, const char *name) {
    // Add a check to prevent empty strings from being added or looked up
    if (name == NULL || name[0] == '\0') {
         fprintf(stderr, "Semantic Error: Parser created a node with an empty name.\n");
         return 1; // This is a failure
    }

    // Check for redeclaration first
    if (lookup_symbol(table, name) != NULL) {
        fprintf(stderr, "Semantic Error: Variable '%s' has already been declared.\n", name);
        return 1; // Failure
    }

    // Create a new symbol
    Symbol *new_symbol = (Symbol*) malloc(sizeof(Symbol));
    if (!new_symbol) {
        perror("Failed to allocate new symbol");
        return 1; // Failure
    }
    new_symbol->name = strdup(name); // Duplicate the name string
    
    // Add it to the head of the list
    new_symbol->next = table->head;
    table->head = new_symbol;

    return 0; // Success
}

Symbol* lookup_symbol(SymbolTable *table, const char *name) {
    if (name == NULL || name[0] == '\0') {
        return NULL; // Don't try to look up an empty string
    }
    
    Symbol *current = table->head;
    while (current != NULL) {
        if (strcmp(current->name, name) == 0) {
            return current;
        }
        current = current->next;
    }
    return NULL; // Not found
}


// --- Main Analysis Function ---

int analyze_semantics(ASTNode *root) {
    if (!root) return 0;

    SymbolTable *table = create_symbol_table();
    printf("--- Semantic Analysis ---\n");
    int error_count = traverse_and_analyze(root, table);

    if (error_count == 0) {
        printf("No semantic errors found.\n");
    } else {
        printf("%d semantic error(s) found.\n", error_count);
    }
    printf("-------------------------\n");

    free_symbol_table(table);
    return error_count;
}


// --- AST Traversal Implementation ---

static int traverse_and_analyze(ASTNode *node, SymbolTable *table) {
    if (!node) return 0;

    int errors = 0;

    switch (node->type) {
        // For nodes that contain lists of other nodes
        case NODE_STATEMENTS: {
            StatementsNode *stmts = (StatementsNode*) node;
            for (int i = 0; i < stmts->count; ++i) {
                errors += traverse_and_analyze(stmts->statements[i], table);
            }
            break;
        }

        // --- Rules that interact with the Symbol Table ---
        case NODE_DECLARATION: {
            DeclarationNode *decl = (DeclarationNode*) node;
            errors += add_symbol(table, decl->name);
            if (decl->init_expr) {
                errors += traverse_and_analyze(decl->init_expr, table);
            }
            break;
        }
        case NODE_VARIABLE: {
            VariableNode *var = (VariableNode*) node;
            if (lookup_symbol(table, var->name) == NULL) {
                fprintf(stderr, "Semantic Error: Variable '%s' is not declared.\n", var->name);
                errors++;
            }
            break;
        }

        // --- Rules that just traverse deeper into the tree ---
        case NODE_ASSIGN: {
            AssignNode *assign = (AssignNode*) node;
            if (lookup_symbol(table, assign->name) == NULL) {
                 fprintf(stderr, "Semantic Error: Variable '%s' is not declared.\n", assign->name);
                 errors++;
            }
            errors += traverse_and_analyze(assign->expr, table);
            break;
        }
        case NODE_PRINT: {
            PrintNode *p = (PrintNode*) node;
            errors += traverse_and_analyze(p->expr, table);
            break;
        }
        case NODE_BINOP: {
            BinOpNode *op = (BinOpNode*) node;
            errors += traverse_and_analyze(op->left, table);
            errors += traverse_and_analyze(op->right, table);
            break;
        }
        case NODE_IF: {
            IfNode *if_node = (IfNode*) node;
            errors += traverse_and_analyze(if_node->condition, table);
            errors += traverse_and_analyze((ASTNode*)if_node->if_block, table);
            if (if_node->else_block) {
                errors += traverse_and_analyze((ASTNode*)if_node->else_block, table);
            }
            break;
        }

        // *** THIS IS THE FIX for the -Wswitch warning ***
        case NODE_WHILE: {
            WhileNode *while_node = (WhileNode*) node;
            errors += traverse_and_analyze(while_node->condition, table);
            errors += traverse_and_analyze((ASTNode*)while_node->body, table);
            break;
        }
        case NODE_FOR: {
            ForNode *for_node = (ForNode*) node;
            
            if (for_node->initializer) {
                errors += traverse_and_analyze(for_node->initializer, table);
            }
            if (for_node->condition) {
                errors += traverse_and_analyze(for_node->condition, table);
            }
            if (for_node->update) {
                errors += traverse_and_analyze(for_node->update, table);
            }
            if (for_node->body) {
                errors += traverse_and_analyze((ASTNode*)for_node->body, table);
            }
            break;
        }
        // *** END OF FIX ***
        
        // Simple nodes with no children to traverse
        case NODE_NUMBER:
            break;
    }

    return errors;
}

