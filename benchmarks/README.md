# AI-Augmented Smart Compiler

MiniC compiles integer programs to MIPS for MARS. The compiler can run a local instruction scheduler, request a Gemini TAC rewrite, or compare both against the same optimized input.

## Build and run

Use a POSIX host with a C compiler, Make, Bison, Flex, libcurl development files and Python 3. Java runs the bundled MARS simulator. The Gemini CLI uses the Python standard library. Install Z3 for symbolic verification.

```sh
python3 -m pip install --target .minic-deps 'z3-solver>=4.13,<5'
make
python3 -B -m unittest discover -s tests
./build/minic benchmarks/cases/hot_loop.mc --schedule
java -Djava.awt.headless=true -jar examples/Mars4_5.jar nc ic benchmarks/cases/hot_loop.s
```

The build embeds the current project directory for finding the Python worker. Rebuild with `make -B` after moving the checkout. Assembly is written beside the source. Set `MINIC_EXPORT_TAC=1` with `--traditional` to export raw and optimized TAC into the current directory's results folder.

| Flag | Behavior |
|---|---|
| `--traditional` | Local C optimizer, allocator and MIPS emitter |
| `--schedule` | Also try local dependency-aware list scheduling and keep a strict static improvement |
| `--ai` | Request a Gemini rewrite of the traditional TAC and compare against traditional |
| `--compare` | Evaluate scheduler and Gemini from the same baseline. Gemini must improve on the current local winner |
| `--hybrid` | Also schedule the verified Gemini rewrite and keep it only if it improves on the current winner |
| `--auto` | Use direct Gemini only if peak live values exceed the selected register budget |
| `--server` or no flag | Keep the original threshold-based local optimizer at localhost port 5000, with local reverification |

Add `--registers N` to any mode for 1–16 allocatable registers (default 8). The allocator uses $t0–$t7 first, then $s0–$s7 in the single-entry, syscall-exit MIPS program. $t8, $t9 and $v1 remain reserved for scratch work. This convention assumes MiniC has no function calls.

```sh
./build/minic benchmarks/cases/hot_loop.mc --schedule --registers 4
./build/minic benchmarks/cases/hot_loop.mc --hybrid --registers 12
```

Direct modes send the optimized TAC to Google and may consume API quota. Set GEMINI_API_KEY in the environment or in a private Git-ignored .env.local in the project root. No Flask service or training dependencies are required for direct modes. A worker failure, missing key or rejected candidate keeps the local winner. The compiler prints COST rows, AI_METRICS JSON when the worker runs and a RESULT line naming the selected variant. The gate value identifies the first worsening metric, a tie or acceptance.

## Scheduling and correctness

The scheduler builds a dependency graph per straight-line region. Edges preserve true, anti- and output dependencies, plus PRINT order. Division, remainder, labels and jumps separate regions. A reverse ready list begins at the region's live-out set from CFG analysis. The heuristic minimizes the change in live values at each step. The allocator measures the proposed sequence before selection.

The AI worker checks canonical TAC, CFG targets and definite assignment, then compares ordered output and final named state. Straight-line TAC uses signed 32-bit Z3 bit-vectors with wraparound, safe division and a two-second solver budget. Symbolic inputs fail closed without Z3. Closed straight-line programs can use concrete execution when Z3 is absent. Branches and loops use bounded execution (10,000 steps per input) and cannot claim formal equivalence. The ordinary compiler gate requires at least one improvement and no increase in peak live values, spill slots, stores, reloads or emitted instruction count. It cannot guarantee faster execution.

## Evaluation

[Register budgets and ablations](benchmarks/ablation.md) · [Phase 1–4 comparison and overhead](benchmarks/phases.md) · [Earlier benchmark studies](benchmarks/README.md)

```sh
python3 -B -m benchmarks.overhead --out /tmp/minic-local.csv
python3 -B -m benchmarks.recheck
```

The first command runs 22 local comparisons. The second rechecks the saved 36 held-out responses without network access. For live measurements add `--ai`, `--compare` or `--hybrid` to the overhead command and specify program names to limit requests.
