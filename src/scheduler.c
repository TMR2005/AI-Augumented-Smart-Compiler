#include "scheduler.h"
#include "pressure_analyzer.h"
#include <stdlib.h>
#include <string.h>

static int reads(FlowNode f, int v) {
    return v >= 0 && (f.left == v || f.right == v);
}

// No motion across control flow or potentially trapping operations.
static int barrier(OpCode op) {
    return op == OP_DIV || op == OP_MOD || op == OP_LABEL ||
           op == OP_GOTO || op == OP_IFZ;
}

static int depends(FlowNode a, FlowNode b) {
    return reads(b, a.def) || reads(a, b.def) || (a.def >= 0 && a.def == b.def) ||
           (a.instruction->op == OP_PRINT && b.instruction->op == OP_PRINT);
}

// Schedule backwards. Eligible instructions have no unscheduled successors.
// Prefer a destination already needed by the suffix and few new live inputs.
// Original order breaks ties. Read-before-write within one TAC is significant.
static void order_block(Allocation *p, int start, int end, int *order) {
    int n = end - start;
    FlowNode *nodes = p->nodes + start;
    unsigned char *edges = calloc(n, n);
    int *pending = calloc(n, sizeof(int));
    unsigned char *live = malloc(p->variables + 1);
    if (!edges || !pending || !live) goto cleanup;
    if (p->variables)
        memcpy(live, p->live_in + (size_t)end * p->variables, p->variables);
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            if (depends(nodes[i], nodes[j])) {
                edges[(size_t)i*n+j] = 1;
                pending[i]++;
            }
        }
    }
    for (int pos = end - 1; pos >= start; --pos) {
        int best = -1, best_score = 100;
        for (int i = n - 1; i >= 0; --i) {
            if (pending[i]) continue;
            FlowNode f = nodes[i];
            int delta = -(f.def >= 0 && live[f.def] && !reads(f, f.def));
            delta += f.left >= 0 && !live[f.left];
            delta += f.right >= 0 && f.right != f.left && !live[f.right];
            int score = 4 * delta - (f.def >= 0 && live[f.def]);
            if (score < best_score) {
                best_score = score;
                best = i;
            }
        }
        order[pos] = start + best;
        pending[best] = -1;
        for (int i = 0; i < best; ++i)
            pending[i] -= edges[(size_t)i*n+best];
        FlowNode f = nodes[best];
        if (f.def >= 0) live[f.def] = 0;
        if (f.left >= 0) live[f.left] = 1;
        if (f.right >= 0) live[f.right] = 1;
    }
cleanup:
    free(live);
    free(pending);
    free(edges);
}

static Address copy_address(Address a) {
    if (a.type == ADDR_VAR) a.content.name = strdup(a.content.name);
    return a;
}

TACInstruction *schedule_tac(TACInstruction *head) {
    Allocation plan = analyze_liveness(head);
    int *order = malloc(sizeof(int) * plan.length);
    TACInstruction *result = NULL, **tail = &result;
    if (!order) goto done;
    for (int i = 0; i < plan.length; ++i) order[i] = i;
    for (int i = 0; i < plan.length;) {
        int start = i;
        while (i < plan.length && !barrier(plan.nodes[i].instruction->op)) ++i;
        if (i - start > 1) order_block(&plan, start, i, order);
        ++i;
    }
    for (int i = 0; i < plan.length; ++i) {
        TACInstruction *old = plan.nodes[order[i]].instruction;
        TACInstruction *node = calloc(1, sizeof(*node));
        if (!node) {
            free_ir(result);
            result = NULL;
            break;
        }
        node->op = old->op;
        node->result = copy_address(old->result);
        node->arg1 = copy_address(old->arg1);
        node->arg2 = copy_address(old->arg2);
        *tail = node;
        tail = &node->next;
    }
done:
    free(order);
    free_allocation(plan);
    return result;
}
