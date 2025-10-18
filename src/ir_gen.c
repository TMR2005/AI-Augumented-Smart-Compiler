#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ir_gen.h"

// --- Global counters for generating unique names ---
static int temp_counter = 0; // For temporary variables (t1, t2, ...)
static int label_counter = 0; // For labels (L1, L2, ...)

// --- Forward declarations for static helper functions ---
static Address generate_ir_for_expr(ASTNode *node, TACInstruction **code_list);
static TACInstruction* generate_ir_for_statement(ASTNode *node);
static TACInstruction* append_code(TACInstruction *list1, TACInstruction *list2);
static void print_address(Address addr);


// --- Helper functions to create names and structures ---

// Creates a new temporary variable name (e.g., "t0", "t1")
static char* new_temp_name() {
    char *name = malloc(16);
    sprintf(name, "t%d", temp_counter++);
    return name;
}

// Creates a new label name (e.g., "L0", "L1")
static char* new_label_name() {
    char *name = malloc(16);
    sprintf(name, "L%d", label_counter++);
    return name;
}

// Creates a new Address struct for a variable or temporary
static Address create_var_addr(char *name) {
    Address addr;
    addr.type = ADDR_VAR;
    addr.content.name = name;
    return addr;
}

// Creates a new Address struct for a constant integer
static Address create_const_addr(int value) {
    Address addr;
    addr.type = ADDR_CONST;
    addr.content.value = value;
    return addr;
}

// Creates a new Address struct for a label
static Address create_label_addr(char *name) {
    Address addr;
    addr.type = ADDR_LABEL;
    addr.content.name = name;
    return addr;
}

// Creates a single TAC instruction
static TACInstruction* create_tac(OpCode op, Address res, Address arg1, Address arg2) {
    TACInstruction *tac = (TACInstruction*) malloc(sizeof(TACInstruction));
    tac->op = op;
    tac->result = res;
    tac->arg1 = arg1;
    tac->arg2 = arg2;
    tac->next = NULL;
    return tac;
}

// --- Main Generation Logic ---

// Public entry point
TACInstruction* generate_ir(ASTNode *root) {
    if (!root) return NULL;
    // Reset counters for each run
    temp_counter = 0;
    label_counter = 0;
    return generate_ir_for_statement(root);
}

// Generates code for a statement (or a list of them)
static TACInstruction* generate_ir_for_statement(ASTNode *node) {
    if (!node) return NULL;

    switch (node->type) {
        case NODE_STATEMENTS: {
            StatementsNode *stmts = (StatementsNode*) node;
            TACInstruction *code = NULL;
            for (int i = 0; i < stmts->count; ++i) {
                code = append_code(code, generate_ir_for_statement(stmts->statements[i]));
            }
            return code;
        }

        case NODE_ASSIGN: {
            AssignNode *assign = (AssignNode*) node;
            TACInstruction *expr_code = NULL;
            Address expr_addr = generate_ir_for_expr(assign->expr, &expr_code);
            Address result_addr = create_var_addr(strdup(assign->name));
            TACInstruction *assign_code = create_tac(OP_ASSIGN, result_addr, expr_addr, (Address){ADDR_EMPTY});
            return append_code(expr_code, assign_code);
        }

        case NODE_DECLARATION: {
            DeclarationNode *decl = (DeclarationNode*) node;
            if (decl->init_expr) {
                TACInstruction *expr_code = NULL;
                Address expr_addr = generate_ir_for_expr(decl->init_expr, &expr_code);
                Address result_addr = create_var_addr(strdup(decl->name));
                TACInstruction *assign_code = create_tac(OP_ASSIGN, result_addr, expr_addr, (Address){ADDR_EMPTY});
                return append_code(expr_code, assign_code);
            }
            return NULL; // No code for non-initialized declarations
        }
        
        case NODE_PRINT: {
            PrintNode *p = (PrintNode*) node;
            TACInstruction *expr_code = NULL;
            Address expr_addr = generate_ir_for_expr(p->expr, &expr_code);
            TACInstruction *print_code = create_tac(OP_PRINT, (Address){ADDR_EMPTY}, expr_addr, (Address){ADDR_EMPTY});
            return append_code(expr_code, print_code);
        }

        case NODE_IF: {
            IfNode *if_n = (IfNode*) node;
            char *label_else = if_n->else_block ? new_label_name() : new_label_name();
            char *label_end = if_n->else_block ? new_label_name() : label_else;


            TACInstruction *cond_code = NULL;
            Address cond_addr = generate_ir_for_expr(if_n->condition, &cond_code);
            
            TACInstruction *ifz_code = create_tac(OP_IFZ, create_label_addr(strdup(label_else)), cond_addr, (Address){ADDR_EMPTY});
            cond_code = append_code(cond_code, ifz_code);
            
            TACInstruction *if_block_code = generate_ir_for_statement((ASTNode*)if_n->if_block);
            cond_code = append_code(cond_code, if_block_code);

            if (if_n->else_block) {
                TACInstruction *goto_end_code = create_tac(OP_GOTO, create_label_addr(strdup(label_end)), (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
                cond_code = append_code(cond_code, goto_end_code);
            }

            TACInstruction *else_label_code = create_tac(OP_LABEL, create_label_addr(label_else), (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            cond_code = append_code(cond_code, else_label_code);

            if (if_n->else_block) {
                TACInstruction *else_block_code = generate_ir_for_statement((ASTNode*)if_n->else_block);
                cond_code = append_code(cond_code, else_block_code);
                TACInstruction *end_label_code = create_tac(OP_LABEL, create_label_addr(label_end), (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
                cond_code = append_code(cond_code, end_label_code);
            }
            return cond_code;
        }
        default: return NULL;
    }
}

// Generates code for an expression and returns the address of the result
static Address generate_ir_for_expr(ASTNode *node, TACInstruction **code_list) {
    if (!node) return (Address){ADDR_EMPTY};

    switch (node->type) {
        case NODE_NUMBER: {
            NumberNode *num = (NumberNode*) node;
            // For numbers, we create a temporary, assign the number to it, and return the temp.
            Address temp_addr = create_var_addr(new_temp_name());
            TACInstruction* assign_code = create_tac(OP_ASSIGN, temp_addr, create_const_addr(num->value), (Address){ADDR_EMPTY});
            *code_list = append_code(*code_list, assign_code);
            return create_var_addr(strdup(temp_addr.content.name));
        }
        case NODE_VARIABLE: {
            VariableNode *var = (VariableNode*) node;
            return create_var_addr(strdup(var->name));
        }
        case NODE_BINOP: {
            BinOpNode *op = (BinOpNode*) node;
            
            Address left_addr = generate_ir_for_expr(op->left, code_list);
            Address right_addr = generate_ir_for_expr(op->right, code_list);

            Address result_addr = create_var_addr(new_temp_name());
            
            OpCode opcode;
            switch (op->op) {
                case '+': opcode = OP_ADD; break;
                case '-': opcode = OP_SUB; break;
                case '*': opcode = OP_MUL; break;
                case '/': opcode = OP_DIV; break;
                default: opcode = OP_ADD; // Should not happen
            }
            
            TACInstruction *op_code = create_tac(opcode, result_addr, left_addr, right_addr);
            *code_list = append_code(*code_list, op_code);

            return create_var_addr(strdup(result_addr.content.name));
        }
        default: return (Address){ADDR_EMPTY};
    }
}


// --- Utility Functions ---

// Appends list2 to the end of list1
static TACInstruction* append_code(TACInstruction *list1, TACInstruction *list2) {
    if (!list1) return list2;
    if (!list2) return list1;
    TACInstruction *current = list1;
    while (current->next != NULL) {
        current = current->next;
    }
    current->next = list2;
    return list1;
}

// ** NEW ** Safely prints any type of address
static void print_address(Address addr) {
    if (addr.type == ADDR_EMPTY) return;
    if (addr.type == ADDR_VAR || addr.type == ADDR_LABEL) {
        printf("%s", addr.content.name);
    } else if (addr.type == ADDR_CONST) {
        printf("%d", addr.content.value);
    }
}

// ** UPDATED ** Prints the IR list to the console safely
void print_ir(TACInstruction *head) {
    TACInstruction *current = head;
    while (current) {
        switch (current->op) {
            case OP_ASSIGN:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                printf("\n");
                break;
            case OP_ADD:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                printf(" + ");
                print_address(current->arg2);
                printf("\n");
                break;
            case OP_SUB:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                printf(" - ");
                print_address(current->arg2);
                printf("\n");
                break;
            case OP_MUL:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                printf(" * ");
                print_address(current->arg2);
                printf("\n");
                break;
            case OP_DIV:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                printf(" / ");
                print_address(current->arg2);
                printf("\n");
                break;
            case OP_PRINT:
                printf("PRINT ");
                print_address(current->arg1);
                printf("\n");
                break;
            case OP_LABEL:
                printf("LABEL ");
                print_address(current->result);
                printf(":\n");
                break;
            case OP_IFZ:
                printf("IFZ ");
                print_address(current->arg1);
                printf(" GOTO ");
                print_address(current->result);
                printf("\n");
                break;
            case OP_GOTO:
                printf("GOTO ");
                print_address(current->result);
                printf("\n");
                break;
        }
        current = current->next;
    }
}

// Frees all memory associated with the IR list
void free_ir(TACInstruction *head) {
    TACInstruction *current = head;
    while (current) {
        TACInstruction *temp = current;
        current = current->next;
        // Free dynamically allocated names within addresses
        if (temp->result.type == ADDR_VAR || temp->result.type == ADDR_LABEL) free(temp->result.content.name);
        if (temp->arg1.type == ADDR_VAR || temp->arg1.type == ADDR_LABEL) free(temp->arg1.content.name);
        if (temp->arg2.type == ADDR_VAR || temp->arg2.type == ADDR_LABEL) free(temp->arg2.content.name);
        free(temp);
    }
}

