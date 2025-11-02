#include "ast.h"

// --- Node Creation Functions ---

ASTNode* create_number_node(int value) {
    NumberNode *node = (NumberNode*) malloc(sizeof(NumberNode));
    node->node.type = NODE_NUMBER;
    node->value = value;
    return (ASTNode*)node;
}

ASTNode* create_variable_node(char *name) {
    VariableNode *node = (VariableNode*) malloc(sizeof(VariableNode));
    node->node.type = NODE_VARIABLE;
    node->name = strdup(name); // Use strdup to copy the string
    return (ASTNode*)node;
}

ASTNode* create_binop_node(char op, ASTNode *left, ASTNode *right) {
    BinOpNode *node = (BinOpNode*) malloc(sizeof(BinOpNode));
    node->node.type = NODE_BINOP;
    node->op = op;
    node->left = left;
    node->right = right;
    return (ASTNode*)node;
}

// --- MODIFIED FUNCTION ---
// Now accepts an initializer expression, which can be NULL
ASTNode* create_declaration_node(char *name, ASTNode *init_expr) {
    DeclarationNode *node = (DeclarationNode*) malloc(sizeof(DeclarationNode));
    node->node.type = NODE_DECLARATION;
    node->name = strdup(name);
    node->init_expr = init_expr; // Store the initializer
    return (ASTNode*)node;
}

ASTNode* create_assign_node(char *name, ASTNode *expr) {
    AssignNode *node = (AssignNode*) malloc(sizeof(AssignNode));
    node->node.type = NODE_ASSIGN;
    node->name = strdup(name);
    node->expr = expr;
    return (ASTNode*)node;
}

ASTNode* create_print_node(ASTNode *expr) {
    PrintNode *node = (PrintNode*) malloc(sizeof(PrintNode));
    node->node.type = NODE_PRINT;
    node->expr = expr;
    return (ASTNode*)node;
}

ASTNode* create_if_node(ASTNode *condition, StatementsNode *if_block, StatementsNode *else_block) {
    IfNode *node = (IfNode*) malloc(sizeof(IfNode));
    node->node.type = NODE_IF;
    node->condition = condition;
    node->if_block = if_block;
    node->else_block = else_block;
    return (ASTNode*)node;
}

ASTNode* create_while_node(ASTNode *condition, StatementsNode *body)
{
    WhileNode *node = (WhileNode*) malloc(sizeof(WhileNode));
    node->node.type = NODE_WHILE;
    node->condition = condition;
    node->body = body;
    return (ASTNode *) node;
}

ASTNode* create_for_node(ASTNode *initializer, ASTNode *condition, ASTNode *update, StatementsNode *body) {
    ForNode *node = (ForNode*) malloc(sizeof(ForNode));
    node->node.type = NODE_FOR;
    node->initializer = initializer;
    node->condition = condition;
    node->update = update;
    node->body = body;
    return (ASTNode*)node;
}

StatementsNode* create_statements_node() {
    StatementsNode *node = (StatementsNode*) malloc(sizeof(StatementsNode));
    node->node.type = NODE_STATEMENTS;
    node->capacity = 10; // Initial capacity
    node->count = 0;
    node->statements = (ASTNode**) malloc(node->capacity * sizeof(ASTNode*));
    return node;
}

void add_statement(StatementsNode *statements, ASTNode *statement) {
    if (statement == NULL) return; // Ignore empty statements (like a lone semicolon)
    // Resize the array if it's full
    if (statements->count >= statements->capacity) {
        statements->capacity *= 2;
        statements->statements = (ASTNode**) realloc(statements->statements, statements->capacity * sizeof(ASTNode*));
    }
    statements->statements[statements->count++] = statement;
}


// --- Memory Freeing Function ---

void free_ast(ASTNode *node) {
    if (node == NULL) return;

    switch (node->type) {
        case NODE_STATEMENTS: {
            StatementsNode *s_node = (StatementsNode*)node;
            for (int i = 0; i < s_node->count; i++) {
                free_ast(s_node->statements[i]);
            }
            free(s_node->statements);
            break;
        }
        // --- MODIFIED CASE ---
        case NODE_DECLARATION: {
            DeclarationNode *d_node = (DeclarationNode*)node;
            free(d_node->name);
            // Free the initializer expression if it exists
            if (d_node->init_expr) {
                free_ast(d_node->init_expr);
            }
            break;
        }
        case NODE_ASSIGN:
            free(((AssignNode*)node)->name);
            free_ast(((AssignNode*)node)->expr);
            break;
        case NODE_PRINT:
            free_ast(((PrintNode*)node)->expr);
            break;
        case NODE_IF:
            free_ast(((IfNode*)node)->condition);
            free_ast((ASTNode*)((IfNode*)node)->if_block);
            if (((IfNode*)node)->else_block) {
                free_ast((ASTNode*)((IfNode*)node)->else_block);
            }
            break;
        
        case NODE_WHILE:
            free_ast(((WhileNode*)node)->condition);
            free_ast((ASTNode*)((WhileNode*)node)->body);
            break;
        
        case NODE_FOR:
            free_ast(((ForNode*)node)->initializer);
            free_ast(((ForNode*)node)->condition);
            free_ast(((ForNode*)node)->update);
            free_ast((ASTNode*)((ForNode*)node)->body);
            break;
        
        case NODE_BINOP:
            free_ast(((BinOpNode*)node)->left);
            free_ast(((BinOpNode*)node)->right);
            break;
        case NODE_VARIABLE:
            free(((VariableNode*)node)->name);
            break;
        case NODE_NUMBER:
            // Nothing extra to free besides the node itself
            break;
    }
    // Free the node struct itself after handling its contents
    free(node);
}

// --- AST Pretty-Printer ---

// Helper function to print indentation
void print_indent(int indent) {
    for (int i = 0; i < indent; i++) {
        printf("  "); // Print two spaces per indent level
    }
}

// Main recursive function to print the AST
void print_ast(ASTNode *node, int indent) {
    if (node == NULL) {
        print_indent(indent);
        printf("NULL_NODE\n");
        return;
    }

    print_indent(indent);

    switch (node->type) {
        case NODE_STATEMENTS: {
            StatementsNode *s_node = (StatementsNode*)node;
            printf("STATEMENTS\n");
            for (int i = 0; i < s_node->count; i++) {
                print_ast(s_node->statements[i], indent + 1);
            }
            break;
        }
        // --- MODIFIED CASE ---
        case NODE_DECLARATION: {
            DeclarationNode *d_node = (DeclarationNode*)node;
            printf("DECLARE: %s\n", d_node->name);
            // Print the initializer expression if it exists
            if (d_node->init_expr) {
                print_indent(indent + 1);
                printf("INITIALIZER:\n");
                print_ast(d_node->init_expr, indent + 2);
            }
            break;
        }
        case NODE_ASSIGN:
            printf("ASSIGN TO: %s\n", ((AssignNode*)node)->name);
            print_ast(((AssignNode*)node)->expr, indent + 1);
            break;
        case NODE_PRINT:
            printf("PRINT\n");
            print_ast(((PrintNode*)node)->expr, indent + 1);
            break;
        case NODE_IF:
            printf("IF\n");
            print_indent(indent + 1); printf("CONDITION:\n");
            print_ast(((IfNode*)node)->condition, indent + 2);
            print_indent(indent + 1); printf("THEN_BLOCK:\n");
            print_ast((ASTNode*)((IfNode*)node)->if_block, indent + 2);
            if (((IfNode*)node)->else_block) {
                print_indent(indent + 1); printf("ELSE_BLOCK:\n");
                print_ast((ASTNode*)((IfNode*)node)->else_block, indent + 2);
            }
            break;
        case NODE_WHILE:
            printf("WHILE\n");
            print_indent(indent + 1); printf("CONDITION:\n");
            print_ast(((WhileNode*)node)->condition, indent + 2);
            print_indent(indent + 1); printf("BODY:\n");
            print_ast((ASTNode*)((WhileNode*)node)->body, indent + 2);
            break;
        case NODE_FOR:
            printf("FOR\n");
            print_indent(indent + 1); printf("INIT:\n");
            print_ast(((ForNode*)node)->initializer, indent + 2);
            print_indent(indent + 1); printf("CONDITION:\n");
            print_ast(((ForNode*)node)->condition, indent + 2);
            print_indent(indent + 1); printf("UPDATE:\n");
            print_ast(((ForNode*)node)->update, indent + 2);
            print_indent(indent + 1); printf("BODY:\n");
            print_ast((ASTNode*)((ForNode*)node)->body, indent + 2);
            break;
        case NODE_BINOP:
            printf("BINOP: %c\n", ((BinOpNode*)node)->op);
            print_ast(((BinOpNode*)node)->left, indent + 1);
            print_ast(((BinOpNode*)node)->right, indent + 1);
            break;
        case NODE_VARIABLE:
            printf("VAR: %s\n", ((VariableNode*)node)->name);
            break;
        case NODE_NUMBER:
            printf("NUM: %d\n", ((NumberNode*)node)->value);
            break;
        default:
            printf("Error: Unknown node type!\n");
            break;
    }
}

