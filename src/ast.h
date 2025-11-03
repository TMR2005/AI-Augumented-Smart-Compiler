#ifndef AST_H
#define AST_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// --- Node Type Enumeration ---
typedef enum {
    NODE_STATEMENTS,
    NODE_DECLARATION,
    NODE_ASSIGN,
    NODE_PRINT,
    NODE_IF,
    NODE_WHILE,
    NODE_FOR,
    NODE_BINOP,
    NODE_VARIABLE,
    NODE_NUMBER
} NodeType;

// --- AST Node Structures ---

// Base struct for all nodes
typedef struct ASTNode {
    NodeType type;
} ASTNode;

// Node for a list of statements
typedef struct StatementsNode {
    ASTNode node;
    ASTNode **statements;
    int count;
    int capacity;
} StatementsNode;

// --- MODIFIED STRUCTURE ---
// Node for a variable declaration (e.g., "int x;" or "int x = 10;")
typedef struct DeclarationNode {
    ASTNode node;
    char *name;
    ASTNode *init_expr; // Can be NULL if there is no initializer
} DeclarationNode;

// Node for an assignment
typedef struct AssignNode {
    ASTNode node;
    char *name;
    ASTNode *expr;
} AssignNode;

// Node for a print statement
typedef struct PrintNode {
    ASTNode node;
    ASTNode *expr;
} PrintNode;

// Node for an if-else statement
typedef struct IfNode {
    ASTNode node;
    ASTNode *condition;
    StatementsNode *if_block;
    StatementsNode *else_block; // Can be NULL
} IfNode;

//Node for while loop statement
typedef struct WhileNode {
    ASTNode node;
    ASTNode *condition;
    StatementsNode *body;
}WhileNode;

//Node for "for" loop statement
typedef struct ForNode {
    ASTNode node;
    ASTNode *initializer;
    ASTNode *condition;
    ASTNode *update;
    StatementsNode *body;
}ForNode;

// Node for a binary operation
typedef struct BinOpNode {
    ASTNode node;
    char op;
    ASTNode *left;
    ASTNode *right;
} BinOpNode;

// Node for referencing a variable
typedef struct VariableNode {
    ASTNode node;
    char *name;
} VariableNode;

// Node for a literal number
typedef struct NumberNode {
    ASTNode node;
    int value;
} NumberNode;


// --- AST Helper Function Prototypes ---

ASTNode* create_number_node(int value);
ASTNode* create_variable_node(char *name);
ASTNode* create_binop_node(char op, ASTNode *left, ASTNode *right);
// --- MODIFIED PROTOTYPE ---
ASTNode* create_declaration_node(char *name, ASTNode *init_expr);
ASTNode* create_assign_node(char *name, ASTNode *expr);
ASTNode* create_print_node(ASTNode *expr);
ASTNode* create_if_node(ASTNode *condition, StatementsNode *if_block, StatementsNode *else_block);
ASTNode* create_while_node(ASTNode *condition, StatementsNode *body);
ASTNode* create_for_node(ASTNode *initializer, ASTNode *condition, ASTNode *update, StatementsNode *body);
StatementsNode* create_statements_node();
void add_statement(StatementsNode *statements, ASTNode *statement);
void free_ast(ASTNode *node);
void print_ast(ASTNode *node, int indent);

#endif // AST_H