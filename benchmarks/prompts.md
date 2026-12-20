# Gemini prompt comparison

Compared 12 MiniC programs in 48 matched program, budget and trial combinations using gemini-3.5-flash-lite. The tables cover 144 measurements. Excluded 0 unmatched rows.

Each strategy gets a fresh request with the same traditionally optimized TAC for each combination. The backend uses the actual register budget for every strategy. Fixed always describes eight registers. Budget-aware names the actual budget. Adaptive also supplies the traditional costs and changes the optimization priorities.

## Selected programs

All runs use hybrid selection. A rejected proposal can fall back to traditional compilation or local scheduling. Verified counts proposals that passed correctness checks. AI selected counts direct or locally scheduled AI wins. MARS output checks compare the final program with the expected output for that input.

| Prompt | Mean peak | Slots | Stores | Reloads | Spill traffic | Static MIPS | Executed MIPS | Verified | AI selected | MARS matches |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| fixed | 7.46 | 62 | 115 | 171 | 286 | 3354 | 18534 | 45/48 | 28/48 | 48/48 |
| budget-aware | 7.46 | 61 | 114 | 170 | 284 | 3364 | 18424 | 41/48 | 29/48 | 48/48 |
| adaptive | 7.50 | 65 | 119 | 185 | 304 | 3408 | 19104 | 33/48 | 24/48 | 48/48 |

## Executed MIPS by register budget

Positive savings mean adaptive used fewer instructions. Totals give more weight to longer runs.

| Registers | Comparisons | Fixed | Budget-aware | Adaptive | Savings vs fixed | Savings vs budget-aware |
|---|---:|---:|---:|---:|---:|---:|
| 4 | 12 | 6951 | 6809 | 7292 | -4.91% | -7.09% |
| 8 | 12 | 4815 | 4798 | 4955 | -2.91% | -3.27% |
| 12 | 12 | 3367 | 3398 | 3493 | -3.74% | -2.80% |
| 16 | 12 | 3401 | 3419 | 3364 | +1.09% | +1.61% |
| All | 48 | 18534 | 18424 | 19104 | -3.08% | -3.69% |

- Against fixed, adaptive used fewer instructions in 9 comparisons, tied in 28 and used more in 11.
- Against budget-aware, adaptive used fewer instructions in 9 comparisons, tied in 26 and used more in 13.

## Program totals across matched budgets

| Program | Comparisons | Fixed | Budget-aware | Adaptive |
|---|---:|---:|---:|---:|
| delay_line | 4 | 2056 | 1996 | 2026 |
| digits | 4 | 521 | 501 | 486 |
| distances | 4 | 2318 | 2129 | 2059 |
| euclid | 4 | 320 | 320 | 325 |
| interpolation | 4 | 2469 | 2460 | 3122 |
| inventory | 4 | 2914 | 2914 | 2914 |
| matrix | 4 | 416 | 424 | 398 |
| moments | 4 | 2900 | 2922 | 2878 |
| polynomial | 4 | 765 | 833 | 941 |
| stencil | 4 | 1555 | 1640 | 1595 |
| thermostat | 4 | 1100 | 1100 | 1100 |
| triangle | 4 | 1200 | 1185 | 1260 |

## Interpretation

At eight registers fixed and budget-aware use identical prompts. Differences there illustrate response variation. These runs measure the combined effect of adaptive priorities and feedback. They cannot separate the two effects. A single round on previously examined programs cannot establish a general speedup. Executed instruction counts exclude API and compiler time. Spill counts are static stores and reloads.

[Raw measurements](prompts.csv) · [Benchmark runner](prompts.py)
