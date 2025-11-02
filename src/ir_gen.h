#ifndef IR_GEN_H
#define IR_GEN_H

#include "ast.h"

// --- Address Types ---
typedef enum {
    ADDR_EMPTY,
    ADDR_VAR,
    ADDR_CONST
} AddressType;

typedef struct {
    AddressType type;
    union {
        char *name;
        int value;
    } content;
} Address;

// --- TAC Instruction Types ---
typedef enum {
    OP_ASSIGN,
    OP_ADD, OP_SUB, OP_MUL, OP_DIV,
    OP_MOD,
    OP_LT,
    OP_GT,
    OP_EQ,
    OP_PRINT,
    // --- CONTROL FLOW OPCODES ---
    OP_LABEL, // Represents a label in the code (e.g., L1:)
    OP_IFZ,   // If Zero: if arg1 is 0, jump to result label
    OP_GOTO   // Unconditional jump to result label
} OpCode;

typedef struct TACInstruction {
    OpCode op;
    Address result; // Destination for assignment, or label for jumps
    Address arg1;
    Address arg2;
    struct TACInstruction *next;
} TACInstruction;

// --- Function Prototypes ---
TACInstruction* generate_ir(ASTNode *ast_root);
void print_ir(TACInstruction *head);
void free_ir(TACInstruction *head);

#endif // IR_GEN_H

