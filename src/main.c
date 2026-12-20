#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>
#include "ast.h"
#include "semantic.h"
#include "ir_gen.h"
#include "optimizer.h"
#include "pressure_analyzer.h"
#include "scheduler.h"
#include "llm_helper.h"
#include "codegen.h"

extern int yyparse(void);
extern FILE *yyin;
extern ASTNode *ast_root;
int g_parse_error_line = 0;


static double now_ms(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000.0 + t.tv_nsec / 1e6;
}

static char *assembly_path(const char *source) {
    const char *base = strrchr(source, '/');
    base = base ? base + 1 : source;
    const char *ext = strrchr(base, '.');
    size_t len = ext && ext != base && strcmp(ext, ".s") ? (size_t)(ext-source) : strlen(source);
    char *path = malloc(len + 3);
    if (path) {
        memcpy(path, source, len);
        strcpy(path + len, ".s");
    }
    return path;
}

static void describe(const char *variant, TACInstruction *ir, const char *decision, int budget) {
    SpillStats s;
    int instructions;
    if (!measure_cost(ir, &s, &instructions, budget)) return;
    if (!strcmp(variant, "traditional")) {
        char feedback[192];
        snprintf(feedback, sizeof feedback,
                 "{\"peak\":%d,\"slots\":%d,\"stores\":%d,\"reloads\":%d,\"static_mips\":%d}",
                 s.peak, s.slots, s.stores, s.reloads, instructions);
        setenv("MINIC_FEEDBACK", feedback, 1);
    }
    printf("COST %s peak=%d slots=%d stores=%d reloads=%d static_mips=%d gate=%s\n",
           variant, s.peak, s.slots, s.stores, s.reloads, instructions, decision);
}

int main(int argc, char **argv) {
    const double begin = now_ms();
    int budget = DEFAULT_REGISTERS, budget_seen = 0;
    const char *mode = NULL, *prompt = NULL;
    for (int i = 2; i < argc; ++i) {
        if (!strcmp(argv[i], "--registers")) {
            if (budget_seen || ++i == argc || !*argv[i] ||
                strspn(argv[i], "0123456789") != strlen(argv[i])) goto usage;
            long count = strtol(argv[i], NULL, 10);
            if (count < 1 || count > MAX_REGISTERS) goto usage;
            budget = (int)count;
            budget_seen = 1;
        } else if (!strcmp(argv[i], "--prompt")) {
            if (prompt || ++i == argc) goto usage;
            prompt = argv[i];
            if (strcmp(prompt, "fixed") && strcmp(prompt, "budget-aware") &&
                strcmp(prompt, "adaptive")) goto usage;
        } else if (!mode) mode = argv[i];
        else goto usage;
    }
    if (!mode) mode = "--server";
    int traditional = !strcmp(mode, "--traditional");
    int hybrid = !strcmp(mode, "--hybrid");
    int compare = !strcmp(mode, "--compare") || hybrid;
    int schedule = !strcmp(mode, "--schedule") || compare;
    int force = !strcmp(mode, "--ai") || compare;
    int server = !strcmp(mode, "--server");
    int automatic = !strcmp(mode, "--auto") || server;
    if (argc < 2 || (prompt && !(force || !strcmp(mode, "--auto"))) || !(traditional || schedule || force || automatic)) {
usage:
        fprintf(stderr, "Usage: minic input.mc [--traditional|--schedule|--ai|--compare|--hybrid|--auto|--server] [--registers 1-%d] [--prompt fixed|budget-aware|adaptive]\n", MAX_REGISTERS);
        return 1;
    }
    setenv("MINIC_PROMPT", prompt ? prompt : "budget-aware", 1);
    unsetenv("MINIC_FEEDBACK");
    yyin = fopen(argv[1], "r");
    if (!yyin) { perror(argv[1]); return 1; }
    int first = fgetc(yyin);
    if (first == EOF) {
        fclose(yyin);
        fprintf(stderr, "Empty input\n");
        return 1;
    }
    ungetc(first, yyin);
    int parse_failed = yyparse();
    fclose(yyin);
    if (parse_failed || g_parse_error_line) return 1;
    if (analyze_semantics(ast_root) > 0) {
        free_ast(ast_root);
        return 1;
    }

    int status = 1;
    char *output = assembly_path(argv[1]);
    TACInstruction *base = generate_ir(ast_root), *scheduled = NULL, *ai = NULL, *combined = NULL;
    // Retain the traditional benchmark export contract. The worker uses private files.
    int inspect = getenv("MINIC_DASHBOARD") != NULL;
    int export_tac = inspect || (traditional && getenv("MINIC_EXPORT_TAC"));
    if (export_tac) {
        mkdir("results", 0700);
        if (serialize_tac_to_file(base, "results/unoptimized_TAC.txt")) goto done;
    }
    optimize_ir(&base);
    if (export_tac && serialize_tac_to_file(base, "results/traditional.tac")) goto done;
    double frontend = now_ms() - begin;
    TACInstruction *best = base;
    const char *winner = "traditional", *ai_gate = "skipped";
    double scheduler_ms = 0, worker_ms = 0;
    describe("traditional", base, "baseline", budget);

    if (schedule) {
        double start = now_ms();
        scheduled = schedule_tac(base);
        const char *reason = performance_rejection(base, scheduled, budget);
        scheduler_ms = now_ms() - start;
        if (scheduled) describe("scheduler", scheduled, reason ? reason : "accept", budget);
        if (!reason) {
            best = scheduled;
            winner = "scheduler";
        }
    }

    if (base && (force || (automatic && analyze_max_register_pressure(base) > budget))) {
        double start = now_ms();
        // Both competitors start from the same traditional TAC.
        ai = llm_optimize_tac(base, server ? "server" : "gemini", budget);
        worker_ms = now_ms() - start;
        ai_gate = "unverified";
        if (ai) {
            const char *reason = performance_rejection(best, ai, budget);
            ai_gate = reason ? reason : "accept";
            describe("ai", ai, ai_gate, budget);
            if (!reason) {
                best = ai;
                winner = "ai";
            }
        }
    }

    // The verified rewrite may become profitable after local scheduling,
    // even if it lost the direct comparison. Never bypass the final gate.
    if (hybrid && ai) {
        double start = now_ms();
        combined = schedule_tac(ai);
        const char *reason = performance_rejection(best, combined, budget);
        scheduler_ms += now_ms() - start;
        if (combined) describe("hybrid", combined, reason ? reason : "accept", budget);
        if (!reason) {
            best = combined;
            winner = "hybrid";
        }
    }

    if (inspect) {
        if (serialize_tac_to_file(best, "results/selected.tac")) goto done;
        puts("BEGIN_AST");
        print_ast(ast_root, 0);
        puts("END_AST");
        Allocation a = allocate_registers(best, budget);
        for (int v = 0; v < a.variables; ++v) {
            printf("VAR %s %d", a.names[v], a.location[v]);
            for (int w = 0; w < a.variables; ++w)
                if (a.edges[(size_t)v*a.variables+w]) printf(" %d", w);
            putchar('\n');
        }
        for (int i = 0; i < a.length; ++i) {
            FlowNode f = a.nodes[i];
            printf("FLOW %d %d", f.target, f.instruction->op != OP_GOTO);
            for (int v = 0; v < a.variables; ++v)
                if (a.live_in[(size_t)i*a.variables+v]) printf(" %d", v);
            putchar('\n');
        }
        free_allocation(a);
    }
    if (!output) goto done;
    FILE *out = fopen(output, "w");
    if (!out) { perror(output); goto done; }
    generate_mips(best, out, budget);
    int failed = ferror(out);
    if (fclose(out) || failed) { perror(output); goto done; }
    printf("RESULT selected=%s ai_gate=%s registers=%d frontend_ms=%.3f scheduler_ms=%.3f worker_ms=%.3f compile_ms=%.3f\n",
           winner, ai_gate, budget, frontend, scheduler_ms, worker_ms, now_ms() - begin);
    printf("MIPS assembly generated in: %s\n", output);
    status = 0;
done:
    free_ast(ast_root);
    free_ir(base);
    free_ir(scheduled);
    free_ir(ai);
    free_ir(combined);
    free(output);
    return status;
}
