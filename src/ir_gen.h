#ifndef IR_GEN_H
#define IR_GEN_H

#include "ast.h"

// --- Enum for TAC Opcodes ---
// Defines the type of operation for a TAC instruction (e.g., ADD, ASSIGN)
typedef enum {
    OP_ASSIGN, // Simple assignment: result = arg1
    OP_ADD,    // result = arg1 + arg2
    OP_SUB,    // result = arg1 - arg2
    OP_MUL,    // result = arg1 * arg2
    OP_DIV,    // result = arg1 / arg2
    OP_LABEL,  // A label for jumps: LABEL L1
    OP_IFZ,    // If Zero jump: IFZ arg1 GOTO result
    OP_GOTO,   // Unconditional jump: GOTO result
    OP_PRINT   // Print a variable: PRINT arg1
} OpCode;

// --- Struct for a TAC Address ---
// An "address" can be a variable name, a constant number, or a label.
typedef enum {
    ADDR_EMPTY,
    ADDR_VAR,
    ADDR_CONST,
    ADDR_LABEL
} AddressType;

typedef struct {
    AddressType type;
    union {
        char *name;    // For ADDR_VAR or ADDR_LABEL
        int value;     // For ADDR_CONST
    } content;
} Address;

// --- Struct for a single TAC Instruction (a Quadruple) ---
typedef struct TACInstruction {
    OpCode op;
    Address result; // Destination
    Address arg1;   // First operand
    Address arg2;   // Second operand
    struct TACInstruction *next; // Pointer to the next instruction in the list
} TACInstruction;

// --- Main function for this module ---
// Traverses the AST and returns the head of a linked list of TAC instructions.
TACInstruction* generate_ir(ASTNode *root);

// --- Helper functions ---
void print_ir(TACInstruction *head);
void free_ir(TACInstruction *head);

#endif // IR_GEN_H
