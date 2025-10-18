#ifndef AST_H
#define AST_H

// Enum to identify the type of an AST node
typedef enum {
    NODE_NUMBER,
    NODE_VARIABLE,
    NODE_BINOP,
    NODE_ASSIGN,
    NODE_DECLARATION,
    NODE_PRINT,
    NODE_IF,
    NODE_STATEMENTS
} NodeType;

// Forward-declare the main AST node struct
typedef struct ASTNode ASTNode;

// Generic AST Node structure. All other nodes will have this as their first member.
struct ASTNode {
    NodeType type;
};

// Node for a sequence of statements (like a code block)
typedef struct {
    ASTNode node;
    ASTNode** statements; // Dynamic array of statement nodes
    int count;           // Number of statements
} StatementsNode;

// Node for a number literal
typedef struct {
    ASTNode node;
    int value;
} NumberNode;

// Node for a variable reference
typedef struct {
    ASTNode node;
    char* name;
} VariableNode;

// Node for a binary operation (e.g., a + b)
typedef struct {
    ASTNode node;
    char op;
    ASTNode* left;
    ASTNode* right;
} BinOpNode;

// Node for an assignment (e.g., x = 10)
typedef struct {
    ASTNode node;
    char* name;
    ASTNode* expr;
} AssignNode;

// Node for a variable declaration (e.g., int x;)
typedef struct {
    ASTNode node;
    char* name;
} DeclarationNode;

// Node for a print statement
typedef struct {
    ASTNode node;
    ASTNode* expr;
} PrintNode;

// Node for an if-else statement
typedef struct {
    ASTNode node;
    ASTNode* condition;
    StatementsNode* if_body;
    StatementsNode* else_body; // Can be NULL
} IfNode;


// --- Function prototypes for creating nodes ---
// (We will implement these in a separate ast.c file later)
ASTNode* create_number_node(int value);
ASTNode* create_variable_node(char* name);
ASTNode* create_binop_node(char op, ASTNode* left, ASTNode* right);
ASTNode* create_assign_node(char* name, ASTNode* expr);
ASTNode* create_declaration_node(char* name);
ASTNode* create_print_node(ASTNode* expr);
ASTNode* create_if_node(ASTNode* condition, StatementsNode* if_body, StatementsNode* else_body);
StatementsNode* create_statements_node();
void add_statement(StatementsNode* list, ASTNode* statement);

void free_ast(ASTNode* node); // Function to free the entire tree

#endif // AST_H
