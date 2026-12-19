#include "pressure_analyzer.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>

static int intern(Allocation *plan, char **names, Address address) {
    if (address.type != ADDR_VAR) return -1;
    for (int i = 0; i < plan->variables; ++i)
        if (!strcmp(names[i], address.content.name)) return i;
    names[plan->variables] = address.content.name;
    return plan->variables++;
}

// Each instruction is a CFG node. The extra empty row represents exit.
static void solve(Allocation *plan, unsigned char *out) {
    int n = plan->variables, changed;
    do {
        changed = 0;
        for (int i = plan->length - 1; i >= 0; --i) {
            FlowNode f = plan->nodes[i];
            unsigned char *in = plan->live_in + (size_t)i * n;
            int before = 0, after = 0;
            for (int v = 0; v < n; ++v) {
                int live = (f.instruction->op != OP_GOTO && in[n + v]) ||
                    (f.target >= 0 && plan->live_in[(size_t)f.target * n + v]);
                out[(size_t)i * n + v] = live;
                int needed = v == f.left || v == f.right || (live && v != f.def);
                changed |= in[v] != needed;
                in[v] = needed;
                before += needed;
                after += live;
            }
            if (before > plan->peak) plan->peak = before;
            if (after > plan->peak) plan->peak = after;
        }
    } while (changed);
}

// Every write conflicts with values that survive it, even for a dead result.
// Entry values act like simultaneous definitions before the first instruction.
static void color(Allocation *plan, unsigned char *out) {
    int n = plan->variables;
    unsigned char *edges = calloc(n, n);
    int *degree = calloc(n, sizeof(int));
    for (int i = -n; i < plan->length; ++i) {
        int d = i < 0 ? -i - 1 : plan->nodes[i].def;
        if (d < 0 || (i < 0 && !plan->live_in[d])) continue;
        unsigned char *live = i < 0 ? plan->live_in : out + (size_t)i * n;
        for (int v = 0; v < n; ++v) {
            if (!live[v] || v == d || edges[(size_t)d*n + v]) continue;
            edges[(size_t)d*n + v] = edges[(size_t)v*n + d] = 1;
            degree[d]++;
            degree[v]++;
        }
    }
    // Peel easy vertices first. When stuck, try a high-degree vertex
    // as a spill candidate, but only spill if it cannot be colored on pop.
    int *stack = malloc(n * sizeof(int));
    for (int i = 0; i < n; ++i) {
        int d = -1;
        for (int v = 0; v < n; ++v) {
            if (degree[v] < 0) continue;
            if (d < 0 || degree[v] > degree[d]) d = v;
            if (degree[v] < plan->budget) {
                d = v;
                break;
            }
        }
        stack[i] = d;
        degree[d] = -1;
        for (int v = 0; v < n; ++v)
            if (degree[v] >= 0 && edges[(size_t)d*n + v]) --degree[v];
    }
    plan->location = malloc(n * sizeof(int));
    for (int v = 0; v < n; ++v) plan->location[v] = -1;
    for (int i = n - 1; i >= 0; --i) {
        int d = stack[i];
        int used[MAX_REGISTERS] = {0};
        for (int v = 0; v < n; ++v) {
            int r = plan->location[v];
            if (edges[(size_t)d*n + v] && r >= 0 && r < plan->budget)
                used[r] = 1;
        }
        int r = 0;
        while (r < plan->budget && used[r]) ++r;
        plan->location[d] = r < plan->budget ? r : plan->budget + plan->spills++;
    }
    free(stack);
    plan->edges = edges;
    free(degree);
}

static Allocation analyze(TACInstruction *head, int budget) {
    Allocation plan = {.budget = budget};
    for (TACInstruction *p = head; p; p = p->next) ++plan.length;
    plan.nodes = calloc(plan.length, sizeof(FlowNode));
    char **names = calloc(plan.length, 3 * sizeof(char *));
    int i = 0;
    for (TACInstruction *p = head; p; p = p->next) {
        FlowNode *f = &plan.nodes[i++];
        f->instruction = p;
        f->def = p->op <= OP_EQ ? intern(&plan, names, p->result) : -1;
        f->left = intern(&plan, names, p->arg1);
        f->right = intern(&plan, names, p->arg2);
        f->target = -1;
        if (p->op == OP_IFZ || p->op == OP_GOTO) {
            int j = 0;
            for (TACInstruction *q = head; q; q = q->next, ++j)
                if (q->op == OP_LABEL && !strcmp(q->result.content.name, p->result.content.name))
                    f->target = j;
        }
    }
    plan.names = names;
    if (plan.variables) {
        plan.live_in = calloc(plan.length + 1, plan.variables);
        unsigned char *out = calloc(plan.length, plan.variables);
        solve(&plan, out);
        if (budget) color(&plan, out);
        free(out);
    }
    return plan;
}

Allocation analyze_liveness(TACInstruction *head) {
    return analyze(head, 0);
}

Allocation allocate_registers(TACInstruction *head, int budget) {
    if (budget < 1 || budget > MAX_REGISTERS) {
        fprintf(stderr, "Invalid register budget: %d\n", budget);
        exit(EXIT_FAILURE);
    }
    return analyze(head, budget);
}

void free_allocation(Allocation plan) {
    free(plan.names);
    free(plan.edges);
    free(plan.nodes);
    free(plan.live_in);
    free(plan.location);
}

int analyze_max_register_pressure(TACInstruction *head) {
    Allocation plan = analyze_liveness(head);
    int peak = plan.peak;
    free_allocation(plan);
    return peak;
}
