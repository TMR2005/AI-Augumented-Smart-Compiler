# AI-Augmented Smart Compiler

**Compiler Design course project** · MiniC compiles a small integer language into MIPS assembly and runs it in the MARS simulator. The dashboard lets you follow a program from source code to machine instructions and see how changing the number of available registers affects the generated code.

The compiler, local scheduler, dashboard and saved benchmark comparisons work without a Gemini API key. Gemini is an optional way to propose an alternative instruction sequence.

## What we built

| Stage | Implementation |
|---|---|
| Front end | Flex tokenizes the source. Bison parses declarations, assignments, arithmetic, conditions, loops and `print` statements into an abstract syntax tree (AST). Semantic checks report errors before code generation. |
| Intermediate code | The compiler lowers the AST into three-address code (TAC), with labels and jumps for control flow. |
| Traditional optimization | Constant folding, algebraic simplification and dead code elimination simplify the TAC. |
| Scheduling | A dependency-aware scheduler reorders independent instructions to reduce the number of values needed at once. |
| Register allocation | Control flow graph (CFG) analysis identifies live values. Graph coloring assigns registers to variables that can safely share them. Values that do not fit get spill slots in memory. |
| MIPS backend | The compiler emits assembly, including spill stores and reloads. MARS runs the result and counts executed instructions. |
| Optional AI optimization | Gemini proposes TAC changes. A correctness verifier and a separate performance check decide whether to use them. |
| Dashboard | React, Tailwind CSS and Flask provide a source editor, diagrams, register and liveness tables, TAC and assembly views, benchmark comparisons, CSV export and session history. |

## Classroom demo

After following the setup below, open **Compiler**, choose [hot_loop.mc](benchmarks/cases/hot_loop.mc), select **Scheduler** and **8 registers**, then click **Compile & run**. The results show both passes side by side.

| Metric | Traditional | Local scheduler |
|---|---:|---:|
| Peak live values | 11 | 3 |
| Spill slots | 4 | 0 |
| Spill stores | 6 | 0 |
| Reloads | 17 | 0 |
| Emitted MIPS instructions | 98 | 58 |

The program prints **855**. The original loop computes nine intermediate values before adding them to a sum. The scheduler moves additions closer to where their inputs are computed. Fewer values stay live together, so the loop fits in eight registers without spilling.

Compare **Traditional TAC** and **Selected TAC**, then open **Analysis** to inspect the control flow, interference graph and register assignments. Try reducing the budget to two registers and watch the spill counts change. These numbers describe one local example. The benchmark tab covers a wider range of programs.

## Build and run from the terminal

Use a POSIX host with a C compiler, Make, Bison, Flex, libcurl development files and Python 3. Java runs the bundled MARS simulator. The Gemini CLI uses the Python standard library. Install Z3 for symbolic verification and pycparser for the external evaluation.

```sh
python3 -m pip install pycparser==3.00 'Flask>=3,<4'
python3 -m pip install --target .minic-deps 'z3-solver>=4.13,<5'
make -B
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

## Run the dashboard

Use Node.js 22.12+ and npm alongside the compiler prerequisites above. From the project root run

```sh
make
python3 -m pip install 'Flask>=3,<4'
npm ci --prefix dashboard
npm run build --prefix dashboard
python3 -B -m dashboard.server
```

Open [MiniC](http://127.0.0.1:5177). Rebuild after frontend changes. Keep the development server on loopback and use trusted programs only. It runs the native compiler and Java locally. The temporary directory isolates files, but does not sandbox the compiler.

- Dashboard reads the archived PolyBench/C and MiniC holdout CSVs. The overview compares hybrid with traditional at the chosen register budget. Each point is one program trial. Spill traffic counts static stores plus reloads. The Gemini filter includes combined wins.
- Benchmarks compares all six arms. Output matches cover the recorded inputs only. Select a row for gate and verification details or load its source into the compiler. The editor starts with local scheduling. Live runs do not overwrite study files or reproduce a cached Gemini response.
- Compiler accepts 1–16 registers. Gemini, Compare and Hybrid require explicit consent to send TAC to Gemini. The key stays on the server. MARS stops after 100,000 instructions or eight seconds. History keeps the last 20 runs in page memory until refresh.
- Analysis uses the compiler's syntax tree and allocation data. Each flow node corresponds to a selected TAC instruction. Large graphs are capped for browser responsiveness. The allocation and liveness tables remain available.

## Phase 8 · Compiler-guided Gemini prompts

In **Compiler**, choose Gemini, Compare or Hybrid, then choose a prompt strategy. **Preview offline** builds the actual system instruction and TAC message locally. Check the consent box only when you want to send them to Gemini. Open **Prompts** to compare saved runs, filter by budget, inspect verification and gate decisions, or export CSV. Refresh reads the latest saved measurements without making API calls.

| `--prompt` | What Gemini receives |
|---|---|
| `fixed` | The original eight-register instruction at every budget |
| `budget-aware` (default) | The actual register count with the original scheduling advice |
| `adaptive` | Actual register count, peak live values, spill slots, stores, reloads, static instruction count and a budget-specific goal |

Adaptive prioritizes spill reduction for 1–4 registers, balances pressure and instruction count for 5–8, focuses on redundant instructions for 9–12 and encourages safe expression reuse for 13–16. All strategies keep the real backend budget, verifier and performance gate. The flag works with `--ai`, `--compare`, `--hybrid` and `--auto`.

The first command below runs one live optimization. The second summarizes the [saved comparison](benchmarks/prompts.md) offline. The third starts or resumes a separate live round of 144 Gemini requests, plus any retries. Use a new output filename after changing the model, prompts, compiler or inputs.

```sh
./build/minic benchmarks/cases/hot_loop.mc --hybrid --registers 4 --prompt adaptive
python3 -B -m benchmarks.prompts
python3 -B -m benchmarks.prompts --live --out /tmp/minic-prompts.csv
```

In the first live round, budget-aware used 18,424 executed instructions across 48 matched cases, fixed used 18,534 and adaptive used 19,104. Adaptive won on the 16-register total but used 3.69% more instructions overall than budget-aware. All 144 selected outputs matched. Budget-aware remains the default. See the [per-budget breakdown](benchmarks/prompts.md).

The dashboard reads `benchmarks/prompts.csv`. To extend that file with a second round use `python3 -B -m benchmarks.prompts --live --rounds 2`, then regenerate the report with `python3 -B -m benchmarks.prompt_report`. The original frozen-candidate ablation stays separate.

## Scheduling and correctness

The scheduler builds a dependency graph per straight-line region. Edges preserve true, anti- and output dependencies, plus PRINT order. Division, remainder, labels and jumps separate regions. A reverse ready list begins at the region's live-out set from CFG analysis. The heuristic minimizes the change in live values at each step. The allocator measures the proposed sequence before selection.

The AI worker checks canonical TAC, CFG targets and definite assignment, then compares ordered output and final named state. Straight-line TAC uses signed 32-bit Z3 bit-vectors with wraparound, safe division and a two-second solver budget. Symbolic inputs fail closed without Z3. Closed straight-line programs can use concrete execution when Z3 is absent. Branches and loops use bounded execution (10,000 steps per input) and cannot claim formal equivalence. The ordinary compiler gate requires at least one improvement and no increase in peak live values, spill slots, stores, reloads or emitted instruction count. It cannot guarantee faster execution.

## Benchmarks and testing

The dashboard includes **1,800 recorded measurements** across 12 MiniC holdout programs and 13 PolyBench/C-derived kernels. Each program has three trials, four register budgets (4, 8, 12 and 16) and six optimization modes. The verified-only mode is a benchmark control that skips the performance check.

For the 13 external kernels at eight registers, hybrid optimization reduced total executed instructions by 6.63% compared with traditional optimization and 3.26% compared with local scheduling. These are instruction counts for the saved runs. Elapsed time also depends on compilation and API overhead.

[External kernel evaluation](benchmarks/external/report.md) · [Register budgets and ablations](benchmarks/ablation.md) · [Optimization comparison and overhead](benchmarks/phases.md) · [Earlier benchmark results](benchmarks/README.md)

```sh
python3 -B -m benchmarks.overhead --out /tmp/minic-local.csv
python3 -B -m benchmarks.recheck
```

The first command runs 22 local comparisons. The second rechecks the saved 36 held-out responses without network access. For live measurements add `--ai`, `--compare` or `--hybrid` to the overhead command and specify program names to limit requests.
