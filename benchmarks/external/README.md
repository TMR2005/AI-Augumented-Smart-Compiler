# External suite reproduction

[Results](report.md) · [Protocol](PLAN.md) · [Paired trials](run/paired.csv) · [Full data](run/measurements.csv)

## Source and license

The [PolyBench/C 4.2.1 beta mirror](https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1/tree/3e872547cef7e5c9909422ef1e6af03cf4e56072) is pinned to commit `3e872547cef7e5c9909422ef1e6af03cf4e56072`. The [upstream](upstream/) directory contains unchanged kernel source files and the [Ohio State University license](upstream/LICENSE.txt). The derived MiniC programs and their generated TAC retain this attribution. Preserve the license when redistributing them.

All kernels from these two groups were included, using original paths of the form `linear-algebra/GROUP/NAME/NAME.c`.

| Group | Kernels |
|---|---|
| [blas](https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1/tree/3e872547cef7e5c9909422ef1e6af03cf4e56072/linear-algebra/blas) | gemm, gemver, gesummv, symm, syr2k, syrk, trmm |
| [kernels](https://github.com/MatthiasJReisinger/PolyBenchC-4.2.1/tree/3e872547cef7e5c9909422ef1e6af03cf4e56072/linear-algebra/kernels) | 2mm, 3mm, atax, bicg, doitgen, mvt |

## What the comparison measures

[The adapter](adapt.py) extracts the computational body of each kernel. The native reference harness retains the original indexed loops, defines integer types and dimensions, and compiles with the local C compiler at -O0 with undefined-behavior sanitization. The reference provides values only. Its code generation is outside this comparison.

An independent path parses each region between the scop pragmas with pycparser. It expands the bounded index loops in source order, replaces array elements by distinct scalar names and translates compound assignments. Both paths use dimensions of two, row-major data, two consecutive invocations on the same storage, alpha 2 and beta 3 where used. Element j of array A (zero-based, flattened) starts at 1 + (sum of character codes of the array name + 3j + j²) modulo 7, with the addition of 1 applied after the modulo. Outputs follow the original dump order. Initializers and printing contribute to instruction counts.

The runner checks raw TAC and the traditional MIPS output against the reference. It checks proposal semantics against the same traditional TAC and simulates each distinct assembly in MARS, including alternatives rejected on static cost. No MARS measurement feeds selection. A failed correctness check cannot pass the AI gate. A mismatched execution aborts the run.

[The six selection policies](../ablation.md) apply to each repeat and budget. Every trial is queried at eight registers even at low pressure. Each budget reuses the same candidate. Models, response IDs, usage and availability are recorded under run/. The raw CSV's verified column is the result for the shared model proposal, including on the traditional row.

## Commands

Use the project root with the prerequisites in the [build guide](../../README.md), a C compiler with UBSan support, and pycparser. The original run used pycparser 3.00.

```sh
python3 -m pip install pycparser==3.00
python3 -B -m benchmarks.external.study replay
cmp benchmarks/external/run/measurements.csv benchmarks/external/run/replay.csv
python3 -B -m benchmarks.external.report
```

Replay reads the frozen inputs, regenerates the native references, verifies the manifest and checks the saved model replies offline. The measurements file is preserved. The report command summarizes the original measurements. The frozen model prompt and compiler source hashes prevent silently mixing different experiments.

A **new live run** uses API quota and sends the derived TAC to Google. Use a new directory to keep archived results separate. Existing trial files in that directory are reused so interruptions can be resumed. Keep the updated report next to its run directory.

```sh
python3 -B -m benchmarks.external.study live --out benchmarks/external/fresh/run
python3 -B -m benchmarks.external.report --out benchmarks/external/fresh/run
```

This study covers adapted linear algebra kernels. Scalarization removes array access patterns and much loop control. Small integer inputs do not exercise floating point, caches, function calls, or large data sizes. No claim about official PolyBench timings or representation of production software is intended.
