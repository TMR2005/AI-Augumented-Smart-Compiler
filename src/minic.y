%{
// --- C Declarations Section ---
#include <stdio.h>
#include <stdlib.h>
#include "ast.h"

// External declarations for the lexer function and error reporting
extern int yylex();
extern int yylineno;
void yyerror(const char *s);

// A global pointer to the root of our final AST
ASTNode *ast_root = NULL;
%}

// --- Bison Declarations Section ---

// Define the types of values that tokens and rules can have.
%union {
    ASTNode *node;
    int ival;
    char *sval;
}

// Define tokens from the lexer and their data types
%token <ival> T_NUMBER
%token <sval> T_ID

// *** FIX 1: Consolidated all tokens, removed duplicates ***
%token T_INT T_PRINT T_IF T_ELSE T_WHILE T_FOR
%token T_ASSIGN T_SEMICOLON T_LPAREN T_RPAREN T_LBRACE T_RBRACE
%token T_PLUS T_MINUS T_MUL T_DIV
%token T_LT T_GT T_EQ

// Define the data types of our grammar rules (non-terminals)
%type <node> program statements statement declaration assignment print_statement if_statement expr term factor
%type <node> while_statement for_statement
%type <node> for_initializer  // *** FIX 2: Added type for the new rule ***

// Define operator precedence and associativity for expressions
%left T_LT T_GT T_EQ
%left T_PLUS T_MINUS
%left T_MUL T_DIV

%%
// --- Grammar Rules Section ---

program:
    statements { 
        // --- DEBUGGING LINE ADDED ---
        printf("DEBUG: 'program' rule matched successfully!\n"); 
        ast_root = $1; 
    }
    ;

statements:
      statement             { $$ = (ASTNode*)create_statements_node(); add_statement((StatementsNode*)$$ , $1); }
    | statements statement  { add_statement((StatementsNode*)$1, $2); $$ = $1; }
    ;

statement:
      declaration T_SEMICOLON   { $$ = $1; }
    | assignment T_SEMICOLON    { $$ = $1; }
    | print_statement T_SEMICOLON { $$ = $1; }
    | if_statement              { $$ = $1; }
    | while_statement           { $$ = $1; }
    | for_statement             { $$ = $1; }
    | T_SEMICOLON               { $$ = NULL; /* Empty statement */ }
    ;

// *** FIX 2: Added the for_initializer rule ***
for_initializer:
      declaration   { $$ = $1; }
    | assignment    { $$ = $1; }
    ;

declaration:
      T_INT T_ID                      { $$ = create_declaration_node($2, NULL); }
    | T_INT T_ID T_ASSIGN expr        { $$ = create_declaration_node($2, $4); }
    ;

assignment:
    T_ID T_ASSIGN expr { $$ = create_assign_node($1, $3); }
    ;

print_statement:
    T_PRINT T_LPAREN expr T_RPAREN { $$ = create_print_node($3); }
    ;

if_statement:
      T_IF T_LPAREN expr T_RPAREN T_LBRACE statements T_RBRACE 
      { $$ = create_if_node($3, (StatementsNode*)$6, NULL); }
    | T_IF T_LPAREN expr T_RPAREN T_LBRACE statements T_RBRACE T_ELSE T_LBRACE statements T_RBRACE 
      { $$ = create_if_node($3, (StatementsNode*)$6, (StatementsNode*)$10); }
    ;

while_statement:
    T_WHILE T_LPAREN expr T_RPAREN T_LBRACE statements T_RBRACE
    {
        $$ = create_while_node($3, (StatementsNode*)$6);
    }
    ;

// *** FIX 2: Updated for_statement to use for_initializer ***
for_statement:
    T_FOR T_LPAREN for_initializer T_SEMICOLON expr T_SEMICOLON assignment T_RPAREN T_LBRACE statements T_RBRACE
    {
        $$ = create_for_node($3, $5, $7, (StatementsNode*)$10);
    }
    ;

expr:
      term              { $$ = $1; }
    | expr T_PLUS term  { $$ = create_binop_node('+', $1, $3); }
    | expr T_MINUS term { $$ = create_binop_node('-', $1, $3); }
    | expr T_LT term    { $$ = create_binop_node('<', $1, $3); }
    | expr T_GT term    { $$ = create_binop_node('>', $1, $3); }
    | expr T_EQ term    { $$ = create_binop_node('=', $1, $3); }
    ;

term:
      factor            { $$ = $1; }
    | term T_MUL factor { $$ = create_binop_node('*', $1, $3); }
    | term T_DIV factor { $$ = create_binop_node('/', $1, $3); }
    ;

factor:
      T_NUMBER              { $$ = create_number_node($1); }
    | T_ID                  { $$ = create_variable_node($1); }
    | T_LPAREN expr T_RPAREN { $$ = $2; }
    ;

%%
// --- C Code Section ---

void yyerror(const char *s) {
    extern int g_parse_error_line;
    g_parse_error_line = yylineno;
    fprintf(stderr, "Error at line %d: %s\n", yylineno, s);
}