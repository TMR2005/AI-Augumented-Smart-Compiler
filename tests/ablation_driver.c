// Emit each distinct candidate for MARS. The Python caller supplies only
// verified Gemini TAC. Gate decisions use the same backend as the CLI.
#include "codegen.h"
#include "pressure_analyzer.h"
#include "scheduler.h"
#include "tac_serializer.h"
#include <stdlib.h>

static void emit_variant(const char *name, TACInstruction *ir, int budget) {
    char filename[64];
    snprintf(filename, sizeof(filename), "%s.s", name);
    FILE *out = fopen(filename, "w");
    if (!out) exit(1);
    SpillStats s = generate_mips(ir, out, budget);
    if (ferror(out) || fclose(out)) exit(1);
    printf("%s %d %d %d %d\n", name, s.peak, s.slots, s.stores, s.reloads);
}

static int gate(const char *arm, TACInstruction *best, TACInstruction *proposal, int budget) {
    const char *reason = performance_rejection(best, proposal, budget);
    printf("gate %s %s\n", arm, reason ? reason : "accept");
    return !reason;
}

int main(int argc, char **argv) {
    if (argc != 3 && argc != 4) return 1;
    int budget = atoi(argv[1]);
    if (budget < 1 || budget > MAX_REGISTERS) return 1;
    TACInstruction *base = deserialize_tac_from_file(argv[2]);
    if (!base) return 1;
    TACInstruction *local = schedule_tac(base);
    if (!local) return 1;
    emit_variant("traditional", base, budget);
    emit_variant("scheduler", local, budget);
    TACInstruction *best = gate("schedule", base, local, budget) ? local : base;
    if (argc == 4) {
        TACInstruction *ai = deserialize_tac_from_file(argv[3]);
        if (!ai) return 1;
        TACInstruction *combined = schedule_tac(ai);
        if (!combined) return 1;
        emit_variant("gemini", ai, budget);
        emit_variant("combined", combined, budget);
        gate("ai", base, ai, budget);
        if (gate("compare", best, ai, budget)) best = ai;
        gate("hybrid", best, combined, budget);
        free_ir(combined);
        free_ir(ai);
    }
    free_ir(local);
    free_ir(base);
    return 0;
}
