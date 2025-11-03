%{
// --- C Declarations Section ---
#include <stdio.h>
#include <stdlib.h>
#include <string.h> // Added for sprintf, strlen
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
%token T_INT T_PRINT T_IF T_ELSE
%token T_ASSIGN T_SEMICOLON T_LPAREN T_RPAREN T_LBRACE T_RBRACE
%token T_PLUS T_MINUS T_MUL T_DIV

// Define the data types of our grammar rules (non-terminals)
%type <node> program statements statement declaration assignment print_statement if_statement expr term factor

// Define operator precedence and associativity for expressions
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
      statement             { $$ = (ASTNode*)create_statements_node();
                              add_statement((StatementsNode*)$$ , $1); }
    | statements statement  { add_statement((StatementsNode*)$1, $2); $$ = $1;
                            }
    ;

statement:
      declaration T_SEMICOLON   { $$ = $1;
                            }
    | assignment T_SEMICOLON    { $$ = $1; }
    |
      print_statement T_SEMICOLON { $$ = $1; }
    |
      if_statement              { $$ = $1;
                            }
    | T_SEMICOLON               { $$ = NULL;
                            /* Empty statement */ }
    ;

declaration:
      T_INT T_ID                      { $$ = create_declaration_node($2, NULL);
                            }
    | T_INT T_ID T_ASSIGN expr        { $$ = create_declaration_node($2, $4);
                            }
    ;

assignment:
    T_ID T_ASSIGN expr { $$ = create_assign_node($1, $3);
                       }
    ;

print_statement:
    T_PRINT T_LPAREN expr T_RPAREN { $$ = create_print_node($3);
                                 }
    ;

if_statement:
      T_IF T_LPAREN expr T_RPAREN T_LBRACE statements T_RBRACE 
      { $$ = create_if_node($3, (StatementsNode*)$6, NULL);
      }
    | T_IF T_LPAREN expr T_RPAREN T_LBRACE statements T_RBRACE T_ELSE T_LBRACE statements T_RBRACE 
      { $$ = create_if_node($3, (StatementsNode*)$6, (StatementsNode*)$10);
      }
    ;

expr:
      term              { $$ = $1;
                        }
    | expr T_PLUS term  { $$ = create_binop_node('+', $1, $3); }
    |
      expr T_MINUS term { $$ = create_binop_node('-', $1, $3); }
    ;
term:
      factor            { $$ = $1;
                        }
    | term T_MUL factor { $$ = create_binop_node('*', $1, $3); }
    |
      term T_DIV factor { $$ = create_binop_node('/', $1, $3); }
    ;
factor:
      T_NUMBER              { $$ = create_number_node($1);
                            }
    | T_ID                  { $$ = create_variable_node($1);
                            }
    | T_LPAREN expr T_RPAREN { $$ = $2; }
    ;
%%
// --- C Code Section ---

// This variable is defined by Flex and holds the text of the last token read
extern char *yytext; 

void yyerror(const char *s) {
    // 1. Print the original, simple error message (now with the token)
    fprintf(stderr, "Error at line %d: %s (near '%s')\n", yylineno, s, yytext);

    // 2. Prepare to call the AI error analyzer
    char command[1024];
    char explanation_buffer[2048] = {0}; // Buffer for the AI's response

    // Construct the command to call the Python script
    // We now pass yytext as the third argument
    sprintf(command, "python3 llm_error_analyzer.py %d \"%s\" \"%s\"", yylineno, s, yytext);

    // 3. Execute the command and open a pipe to read its output
    FILE* pipe = popen(command, "r");
    if (!pipe) {
        perror("popen failed to run AI analyzer");
        return;
    }

    // 4. Read the entire explanation from the Python script
    fread(explanation_buffer, sizeof(char), sizeof(explanation_buffer) - 1, pipe);
    pclose(pipe);

    // 5. Print the human-friendly explanation from the AI
    if (strlen(explanation_buffer) > 0) {
        printf("\n--- AI Explanation ---\n");
        printf("%s\n", explanation_buffer);
        printf("----------------------\n");
    }
}