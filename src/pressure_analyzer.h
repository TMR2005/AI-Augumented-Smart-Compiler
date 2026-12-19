#ifndef PRESSURE_ANALYZER_H
#define PRESSURE_ANALYZER_H
#include "ir_gen.h"

enum { DEFAULT_REGISTERS = 8, MAX_REGISTERS = 16 };

typedef struct {
    TACInstruction *instruction;
    int def, left, right, target;
} FlowNode;

typedef struct {
    int length, variables, peak, spills, budget;
    FlowNode *nodes;
    char **names; // Borrowed TAC identifiers, indexed by variable
    unsigned char *edges; // Symmetric interference matrix
    int *location; // Register number or budget + spill slot
    unsigned char *live_in; // Row-major instruction x variable matrix
} Allocation;

Allocation analyze_liveness(TACInstruction *head);
Allocation allocate_registers(TACInstruction *head, int budget);
void free_allocation(Allocation plan);
int analyze_max_register_pressure(TACInstruction *head);
#endif
