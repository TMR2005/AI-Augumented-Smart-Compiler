#include "codegen.h"
#include "pressure_analyzer.h"

// Reserve t8/t9 for operands and v1 for a spilled destination.
static const char *registers[MAX_REGISTERS] = {
    "$t0", "$t1", "$t2", "$t3", "$t4", "$t5", "$t6", "$t7",
    // MiniC emits one main that exits via syscall and never calls a function.
    "$s0", "$s1", "$s2", "$s3", "$s4", "$s5", "$s6", "$s7"
};

static const char *read_operand(FILE *out, Allocation *plan, SpillStats *stats,
                                Address a, int id, const char *scratch) {
    if (a.type == ADDR_CONST) {
        fprintf(out, "\tli %s, %d\n", scratch, a.content.value);
    } else {
        int r = plan->location[id];
        if (r < plan->budget) return registers[r];
        fprintf(out, "\tlw %s, spill_%d\n\tnop\n", scratch, r - plan->budget);
        stats->reloads++;
    }
    return scratch;
}

SpillStats generate_mips(TACInstruction *head, FILE *out, int budget) {
    static const char *ops[] = {
        [OP_ADD]="addu", [OP_SUB]="subu", [OP_MUL]="mul", [OP_DIV]="div",
        [OP_MOD]="rem", [OP_LT]="slt", [OP_GT]="sgt", [OP_EQ]="seq"
    };
    Allocation plan = allocate_registers(head, budget);
    SpillStats stats = {.peak = plan.peak, .slots = plan.spills};
    fprintf(out, ".data\n");
    for (int i = 0; i < plan.spills; ++i)
        fprintf(out, "spill_%d: .word 0\n", i);
    fprintf(out, ".text\n.globl main\nmain:\n");
    for (int v = 0; v < plan.variables; ++v)
        if (plan.live_in[v] && plan.location[v] < budget)
            fprintf(out, "\tmove %s, $zero\n", registers[plan.location[v]]);

    for (int i = 0; i < plan.length; ++i) {
        FlowNode f = plan.nodes[i];
        TACInstruction *p = f.instruction;
        if (p->op == OP_LABEL) {
            fprintf(out, "block_%s:\n", p->result.content.name);
            continue;
        }
        if (p->op == OP_GOTO) {
            fprintf(out, "\tj block_%s\n\tnop\n", p->result.content.name);
            continue;
        }
        const char *a = read_operand(out, &plan, &stats, p->arg1, f.left, "$t8");
        if (p->op == OP_IFZ) {
            fprintf(out, "\tbeqz %s, block_%s\n\tnop\n", a, p->result.content.name);
            continue;
        }
        if (p->op == OP_PRINT) {
            fprintf(out, "\tmove $a0, %s\n\tli $v0, 1\n\tsyscall\n"
                         "\tli $a0, 10\n\tli $v0, 11\n\tsyscall\n", a);
            continue;
        }
        int r = plan.location[f.def];
        const char *dest = r < budget ? registers[r] : "$v1";
        if (p->op == OP_ASSIGN) {
            if (dest != a) fprintf(out, "\tmove %s, %s\n", dest, a);
        } else {
            const char *b = read_operand(out, &plan, &stats, p->arg2, f.right, "$t9");
            fprintf(out, "\t%s %s, %s, %s\n", ops[p->op], dest, a, b);
        }
        if (r >= budget) {
            fprintf(out, "\tsw %s, spill_%d\n", dest, r - budget);
            stats.stores++;
        }
    }
    fprintf(out, "\tli $v0, 10\n\tsyscall\n");
    free_allocation(plan);
    return stats;
}

// Count emitted instructions before pseudo-instruction expansion. Labels and
// directives are unindented. A failed measurement always keeps the baseline.
int measure_cost(TACInstruction *head, SpillStats *stats, int *instructions, int budget) {
    FILE *stream = tmpfile();
    if (!stream) return 0;
    *stats = generate_mips(head, stream, budget);
    if (ferror(stream) || fseek(stream, 0, SEEK_SET)) {
        fclose(stream);
        return 0;
    }
    int start = 1, ch;
    *instructions = 0;
    while ((ch = fgetc(stream)) != EOF) {
        if (start && ch == '\t') ++*instructions;
        start = ch == '\n';
    }
    int ok = !ferror(stream);
    return fclose(stream) == 0 && ok;
}

const char *performance_rejection(TACInstruction *baseline, TACInstruction *candidate, int budget) {
    SpillStats a, b;
    int before, after;
    if (!baseline || !candidate || !measure_cost(baseline, &a, &before, budget) ||
        !measure_cost(candidate, &b, &after, budget)) return "measurement_failed";
    if (b.peak > a.peak) return "peak";
    if (b.slots > a.slots) return "slots";
    if (b.stores > a.stores) return "stores";
    if (b.reloads > a.reloads) return "reloads";
    if (after > before) return "static_mips";
    if (b.peak == a.peak && b.slots == a.slots && b.stores == a.stores &&
        b.reloads == a.reloads && after == before) return "tie";
    return NULL;
}
