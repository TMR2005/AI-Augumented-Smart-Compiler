#include "ir_gen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ast.h" // Make sure AST node definitions are included

// --- State for IR Generation ---
static int temp_counter = 0;
static int label_counter = 0;
static TACInstruction *ir_head = NULL;
static TACInstruction *ir_tail = NULL;

// --- Helper Functions ---
static char* new_temp() {
    char *name = malloc(10);
    sprintf(name, "t%d", temp_counter++);
    return name;
}

static char* new_label() {
    char *name = malloc(10);
    sprintf(name, "L%d", label_counter++);
    return name;
}

// --- FIX: emit() MUST strdup() all incoming variable strings ---
// This ensures each instruction "owns" its own copy of the string data.
// This prevents double-free errors when free_ir() is called.
static void emit(OpCode op, Address res, Address arg1, Address arg2) {
    TACInstruction *instr = (TACInstruction*)calloc(1, sizeof(TACInstruction));
    instr->op = op;
    
    // Copy result, strdup-ing if it's a variable
    instr->result = res;
    if (res.type == ADDR_VAR && res.content.name != NULL) {
        instr->result.content.name = strdup(res.content.name);
    }

    // Copy arg1, strdup-ing if it's a variable
    instr->arg1 = arg1;
    if (arg1.type == ADDR_VAR && arg1.content.name != NULL) {
        instr->arg1.content.name = strdup(arg1.content.name);
    }

    // Copy arg2, strdup-ing if it's a variable
    instr->arg2 = arg2;
    if (arg2.type == ADDR_VAR && arg2.content.name != NULL) {
        instr->arg2.content.name = strdup(arg2.content.name);
    }

    instr->next = NULL;

    if (ir_head == NULL) {
        ir_head = ir_tail = instr;
    } else {
        ir_tail->next = instr;
        ir_tail = instr;
    }
}

// --- AST Traversal and IR Generation ---
static Address traverse_and_generate(ASTNode* node); // Forward declaration

static void generate_from_statements(StatementsNode* node) {
    if (!node) return;
    for (int i = 0; i < node->count; i++) {
        traverse_and_generate(node->statements[i]);
    }
}

// Helper to free a temporary address string (if it is one)
static void free_temp_address(Address addr) {
    if (addr.type == ADDR_VAR && addr.content.name != NULL && addr.content.name[0] == 't') {
        free(addr.content.name);
    }
}

static Address traverse_and_generate(ASTNode* node) {
    if (!node) return (Address){ADDR_EMPTY};

    switch (node->type) {
        case NODE_NUMBER:
            return (Address){ADDR_CONST, .content.value = ((NumberNode*)node)->value};
        case NODE_VARIABLE:
            // We strdup here so the caller can safely free it.
            return (Address){ADDR_VAR, .content.name = strdup(((VariableNode*)node)->name)};
        case NODE_BINOP: {
            Address left = traverse_and_generate(((BinOpNode*)node)->left);
            Address right = traverse_and_generate(((BinOpNode*)node)->right);
            // Create a temporary for the result
            Address temp = {ADDR_VAR, .content.name = new_temp()};
            OpCode op;
            switch (((BinOpNode*)node)->op) {
                case '+': op = OP_ADD; break;
                case '-': op = OP_SUB; break;
                case '*': op = OP_MUL; break;
                case '/': op = OP_DIV; break;
                case '%': op = OP_MOD; break;
                case '<': op = OP_LT; break;
                case '>': op = OP_GT; break;
                case '=': op = OP_EQ; break; // Assuming '=' is '=='
                default: op = -1;
            }
            
            // emit() will strdup "tN", "left", and "right" for its own use
            emit(op, temp, left, right);
            
            // We created left, right, and temp. We must free them.
            free_temp_address(left); 
            free_temp_address(right);
            // We return 'temp' for the caller to use, so the CALLER must free it.
            
            return temp; // Return the temporary
        }
        case NODE_ASSIGN: {
            // Create the result address
            Address res = {ADDR_VAR, .content.name = strdup(((AssignNode*)node)->name)};
            // Generate the expression
            Address val = traverse_and_generate(((AssignNode*)node)->expr);
            
            // emit() will strdup "res" and "val"
            emit(OP_ASSIGN, res, val, (Address){ADDR_EMPTY});
            
            // We created res and val. We must free them.
            free(res.content.name);
            free_temp_address(val);
            
            // Return an empty address as assignment doesn't bubble up
            return (Address){ADDR_EMPTY};
        }
        case NODE_DECLARATION: {
            if (((DeclarationNode*)node)->init_expr) {
                Address res = {ADDR_VAR, .content.name = strdup(((DeclarationNode*)node)->name)};
                Address val = traverse_and_generate(((DeclarationNode*)node)->init_expr);
                
                // emit() will strdup "res" and "val"
                emit(OP_ASSIGN, res, val, (Address){ADDR_EMPTY});
                
                // We created res and val. We must free them.
                free(res.content.name);
                free_temp_address(val);
            }
            return (Address){ADDR_EMPTY};
        }
        case NODE_PRINT: {
            Address val = traverse_and_generate(((PrintNode*)node)->expr);
            // emit() will strdup "val"
            emit(OP_PRINT, (Address){ADDR_EMPTY}, val, (Address){ADDR_EMPTY});
            // We created val. We must free it.
            free_temp_address(val);
            return (Address){ADDR_EMPTY};
        }
        case NODE_STATEMENTS: {
            generate_from_statements((StatementsNode*)node);
            return (Address){ADDR_EMPTY};
        }
        case NODE_IF: {
            Address condition = traverse_and_generate(((IfNode*)node)->condition);
            char* else_label_name = new_label();
            char* end_label_name = new_label();
            Address else_label = {ADDR_VAR, .content.name = else_label_name};
            Address end_label = {ADDR_VAR, .content.name = end_label_name};

            // emit() will strdup "else_label" and "condition"
            emit(OP_IFZ, else_label, condition, (Address){ADDR_EMPTY});
            
            generate_from_statements(((IfNode*)node)->if_block);
            
            // emit() will strdup "end_label"
            emit(OP_GOTO, end_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            // emit() will strdup "else_label"
            emit(OP_LABEL, else_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});

            if (((IfNode*)node)->else_block) {
                generate_from_statements(((IfNode*)node)->else_block);
            }
            
            // emit() will strdup "end_label"
            emit(OP_LABEL, end_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            // --- FIX ---
            // We created condition, else_label, and end_label. We must free them.
            free_temp_address(condition);
            free(else_label_name);
            free(end_label_name);
            // --- END FIX ---
            
            return (Address){ADDR_EMPTY};
        }
        case NODE_WHILE: {
            char* start_label_name = new_label(); 
            char* end_label_name = new_label(); 
            Address start_label = {ADDR_VAR, .content.name = start_label_name};
            Address end_label = {ADDR_VAR, .content.name = end_label_name};
            
            // emit() will strdup "start_label"
            emit(OP_LABEL, start_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            Address condition = traverse_and_generate(((WhileNode*)node)->condition);
            
            // emit() will strdup "end_label" and "condition"
            emit(OP_IFZ, end_label, condition, (Address){ADDR_EMPTY});
            
            generate_from_statements(((WhileNode*)node)->body);
            
            // emit() will strdup "start_label"
            emit(OP_GOTO, start_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            // emit() will strdup "end_label"
            emit(OP_LABEL, end_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});

            // --- FIX ---
            // We created condition, start_label, and end_label. We must free them.
            free_temp_address(condition);
            free(start_label_name);
            free(end_label_name);
            // --- END FIX ---
            
            return (Address){ADDR_EMPTY};
        }
        case NODE_FOR: {
            char* cond_label_name = new_label(); 
            char* update_label_name = new_label(); 
            char* end_label_name = new_label(); 
            Address cond_label = {ADDR_VAR, .content.name = cond_label_name};
            Address update_label = {ADDR_VAR, .content.name = update_label_name};
            Address end_label = {ADDR_VAR, .content.name = end_label_name};
            
            // 1. Init
            if (((ForNode*)node)->initializer)
                traverse_and_generate(((ForNode*)node)->initializer);
            
            // 2. Condition Label
            emit(OP_LABEL, cond_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            // 3. Condition Check
            Address condition = traverse_and_generate(((ForNode*)node)->condition);
            
            // 4. Jump to end if false
            emit(OP_IFZ, end_label, condition, (Address){ADDR_EMPTY});

            // 5. Generate the loop body
            generate_from_statements(((ForNode*)node)->body);
            
            // 6. Update Label
            emit(OP_LABEL, update_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            // 7. Update expression
            if (((ForNode*)node)->update)
                traverse_and_generate(((ForNode*)node)->update);
            
            // 8. Jump back to condition
            emit(OP_GOTO, cond_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            // 9. End Label
            emit(OP_LABEL, end_label, (Address){ADDR_EMPTY}, (Address){ADDR_EMPTY});
            
            // --- FIX ---
            // We created condition, and three labels. We must free them.
            free_temp_address(condition);
            free(cond_label_name);
            free(update_label_name);
            free(end_label_name);
            // --- END FIX ---
            
            return (Address){ADDR_EMPTY};
        }
        default: return (Address){ADDR_EMPTY};
    }
}

TACInstruction* generate_ir(ASTNode *ast_root) {
    ir_head = ir_tail = NULL;
    temp_counter = 0;
    label_counter = 0;
    traverse_and_generate(ast_root);
    return ir_head;
}


// --- Utility Functions (Required for linking) ---

static void print_address(Address addr) {
    if (addr.type == ADDR_EMPTY) return;
    if (addr.type == ADDR_VAR) {
        // Handle potential NULL pointer just in case
        if (addr.content.name) {
            printf("%s", addr.content.name);
        } else {
            printf("<NULL_VAR>");
        }
    } else if (addr.type == ADDR_CONST) {
        printf("%d", addr.content.value);
    }
}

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
            case OP_SUB:
            case OP_MUL:
            case OP_DIV:
            case OP_MOD:
            case OP_LT:
            case OP_GT:
            case OP_EQ:
                print_address(current->result);
                printf(" = ");
                print_address(current->arg1);
                char op_char = (current->op == OP_ADD) ? '+' :
                                (current->op == OP_SUB) ? '-' :
                                (current->op == OP_MUL) ? '*' :
                                (current->op == OP_DIV) ? '/' :
                                (current->op == OP_MOD) ? '%' :
                                (current->op == OP_LT)  ? '<' :
                                (current->op == OP_GT)  ? '>' : '=';
                printf(" %c ", op_char);
                print_address(current->arg2);
                printf("\n");
                break;
            case OP_PRINT:
                printf("PRINT ");
                print_address(current->arg1);
                printf("\n");
                break;
            case OP_LABEL:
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

// --- FIX: free_ir() is now correct ---
// Because emit() strdup'd all strings, each instruction owns its own
// memory. We can now safely free all of them.
static void free_address_content(Address addr) {
    if (addr.type == ADDR_VAR && addr.content.name != NULL) {
        free(addr.content.name);
    }
}

void free_ir(TACInstruction *head) {
    TACInstruction *current = head;
    while (current) {
        TACInstruction *temp = current;
        current = current->next;
        
        // Free all strings owned by this instruction
        free_address_content(temp->result);
        free_address_content(temp->arg1);
        free_address_content(temp->arg2);
        
        // Free the instruction struct itself
        free(temp);
    }
}
