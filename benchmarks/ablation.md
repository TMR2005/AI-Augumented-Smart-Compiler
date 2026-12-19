# Phase 5 · Register budgets and ablations

12 MiniC programs × 3 recorded Gemini responses × 4 budgets × 6 arms. All selected outputs matched the C references.

The same Gemini responses, generated with an eight-register prompt, were allocated again at each budget. This isolates backend sensitivity. It does not estimate how Gemini would respond to a new prompt at each budget. No fresh calls are required. The inputs come from the earlier held-out study and have since been inspected.

## Executed MIPS instructions

Each number is a suite total averaged across rounds. The last column compares suite totals at the same budget.

| Registers | Traditional | Schedule | Verified only | Gated Gemini | Compare | Hybrid | Hybrid reduction |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 8,292.0 | 7,781.0 | 7,346.3 | 7,339.7 | 7,136.0 | 6,879.0 | 17.0% |
| 8 | 5,734.0 | 5,205.0 | 5,115.3 | 5,115.3 | 4,754.3 | 4,657.0 | 18.8% |
| 12 | 3,939.0 | 3,716.0 | 3,649.0 | 3,639.0 | 3,500.0 | 3,419.3 | 13.2% |
| 16 | 3,782.0 | 3,718.0 | 3,457.0 | 3,447.0 | 3,467.0 | 3,386.3 | 10.5% |

## What the extra scheduler pass contributed

Compare and hybrid use the same local winner and the same verified model response. Only hybrid can also choose a scheduled version of the response. Program counts use the mean over repeats.

| Registers | Combined selected | Fewer instructions | Equal | More | Suite instructions saved |
|---:|---:|---:|---:|---:|---:|
| 4 | 4/36 | 2 | 10 | 0 | 257.0 |
| 8 | 4/36 | 2 | 10 | 0 | 97.3 |
| 12 | 4/36 | 2 | 10 | 0 | 80.7 |
| 16 | 4/36 | 2 | 10 | 0 | 80.7 |

## Allocation and code size

Peak is the mean maximum live count per program. Remaining columns are suite totals averaged over rounds. Stores and reloads count emitted instructions once, independent of loop iterations.

| Registers | Arm | Peak | Slots | Stores | Reloads | Static MIPS |
|---:|---|---:|---:|---:|---:|---:|
| 4 | traditional | 8.42 | 70.0 | 109.0 | 204.0 | 1288.0 |
| 4 | schedule | 7.75 | 59.0 | 98.0 | 176.0 | 1222.0 |
| 4 | verified_only | 7.75 | 54.0 | 92.0 | 147.7 | 1118.0 |
| 4 | ai | 7.75 | 54.0 | 92.0 | 147.0 | 1119.3 |
| 4 | compare | 7.31 | 48.3 | 86.3 | 136.0 | 1107.7 |
| 4 | hybrid | 7.31 | 46.7 | 84.7 | 125.7 | 1071.7 |
| 8 | traditional | 8.42 | 26.0 | 49.0 | 82.0 | 978.0 |
| 8 | schedule | 7.75 | 19.0 | 35.0 | 56.0 | 912.0 |
| 8 | verified_only | 7.75 | 19.7 | 41.3 | 63.0 | 896.7 |
| 8 | ai | 7.75 | 19.7 | 41.3 | 63.0 | 896.7 |
| 8 | compare | 7.14 | 13.7 | 28.3 | 40.0 | 852.7 |
| 8 | hybrid | 7.14 | 13.3 | 27.7 | 39.3 | 836.3 |
| 12 | traditional | 8.42 | 1.0 | 2.0 | 5.0 | 780.0 |
| 12 | schedule | 7.58 | 0.0 | 0.0 | 0.0 | 764.0 |
| 12 | verified_only | 7.75 | 1.0 | 2.0 | 5.0 | 744.3 |
| 12 | ai | 8.25 | 1.0 | 2.0 | 5.0 | 736.3 |
| 12 | compare | 7.47 | 0.0 | 0.0 | 0.0 | 735.3 |
| 12 | hybrid | 7.47 | 0.0 | 0.0 | 0.0 | 721.0 |
| 16 | traditional | 8.42 | 0.0 | 0.0 | 0.0 | 775.0 |
| 16 | schedule | 7.58 | 0.0 | 0.0 | 0.0 | 768.0 |
| 16 | verified_only | 7.75 | 0.0 | 0.0 | 0.0 | 732.3 |
| 16 | ai | 8.25 | 0.0 | 0.0 | 0.0 | 724.3 |
| 16 | compare | 7.47 | 0.0 | 0.0 | 0.0 | 732.3 |
| 16 | hybrid | 7.47 | 0.0 | 0.0 | 0.0 | 718.0 |

## Selection rules

- **Traditional** uses C optimization and the graph-coloring allocator.
- **Schedule** adds the local scheduler, retaining a static improvement.
- **Verified only** uses every correctness-checked Gemini proposal without a cost gate. This is experimental only.
- **Gated Gemini** compares that proposal against traditional using the static cost gate.
- **Compare** takes the schedule winner first, then challenges it with the verified proposal.
- **Hybrid** additionally schedules the verified proposal and tests it against the compare winner.

A static improvement must reduce at least one of peak, slots, stores, reloads or static instructions without increasing any of them. Ties keep the incumbent. The benchmark never uses MARS execution counts to choose a winner. A verification failure leaves the local result intact. The CSV verification columns describe the shared Gemini input. The gate column describes each arm’s last decision. Identical assembly is simulated once and checked against each expected output. The results measure instruction counts rather than elapsed execution time or API overhead.

[Measurements](ablation.csv) · [Run instructions](README.md) · [Original study](holdout/supplement/report.md)
