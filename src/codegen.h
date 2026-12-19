#ifndef CODEGEN_H
#define CODEGEN_H
#include "ir_gen.h"
#include <stdio.h>

typedef struct {
    int peak, slots, stores, reloads;
} SpillStats;

SpillStats generate_mips(TACInstruction *head, FILE *output_file, int budget);
int measure_cost(TACInstruction *head, SpillStats *stats, int *instructions, int budget);
// NULL means the verified candidate strictly improves the static cost.
const char *performance_rejection(TACInstruction *baseline, TACInstruction *candidate, int budget);
#endif
