# Gemini Flash-Lite on the expanded suite

The gate accepted 7 of 10 candidates. All selected outputs matched the references. Each program ran once per measured variant.

| Metric | Traditional | Selected | Reduction |
|---|---:|---:|---:|
| Mean per-program peak | 8.1 | 5.5 | 32.1% |
| Spill slots | 25 | 14 | 44.0% |
| Spill stores | 34 | 21 | 38.2% |
| Reloads | 63 | 32 | 49.2% |
| Static MIPS instructions | 781 | 650 | 16.8% |
| Executed MIPS instructions | 2099 | 1295 | 38.3% |

## Prompt comparison

The first expanded pass used general scheduling guidance. The second listed required user destinations for each program. Both columns include traditional fallbacks.

| Metric | First pass | Revised request |
|---|---:|---:|
| Accepted | 4 | 7 |
| Verification fallbacks | 1 | 1 |
| Spill operations | 74 | 53 |
| Executed instructions | 1368 | 1295 |

## Program results

Arrows show traditional → selected. Spill operations count emitted stores and reloads. The raw column shows executed instructions before the performance gate.

| Program | Peak | Slots | Spill operations | Raw executed | Executed | Decision |
|---|---:|---:|---:|---:|---:|---|
| test | 1 → 1 | 0 → 0 | 0 → 0 | 16 | 17 → 16 | accepted |
| pressure_test | 0 → 0 | 0 → 0 | 0 → 0 | 31 | 31 → 31 | fallback_unchanged |
| loops | 5 → 5 | 0 → 0 | 0 → 0 | 134 | 150 → 134 | accepted |
| loop_pressure | 13 → 13 | 6 → 6 | 26 → 26 | 200 | 200 → 200 | fallback_unchanged |
| wide_sum | 12 → 12 | 5 → 5 | 15 → 15 | — | 132 → 132 | fallback_verification |
| ordered_prints | 10 → 2 | 3 → 0 | 9 → 0 | 111 | 145 → 111 | accepted |
| branch_join | 10 → 4 | 3 → 0 | 9 → 0 | 66 | 103 → 66 | accepted |
| hot_loop | 11 → 3 | 4 → 0 | 23 → 0 | 375 | 1035 → 375 | accepted |
| eight_live | 8 → 4 | 1 → 0 | 3 → 0 | 52 | 68 → 52 | accepted |
| carried_state | 11 → 11 | 3 → 3 | 12 → 12 | 178 | 218 → 178 | accepted |

## Interpretation

The benchmark requests all cases and vetoes increases in MARS instruction counts. Normal compilation requests rewrites only above eight live values and uses static checks. These fixed examples emphasize register pressure. Counts do not measure elapsed time, API costs or dynamic spill traffic. The earlier four-case run used a different prompt and a moving model alias, so this comparison cannot isolate the effect of the prompt.

[Full measurements](gemini-expanded.csv) · [Saved TAC](gemini-expanded/) · [Method and commands](README.md)
