# Phase 6 · PolyBench/C-derived external evaluation

## Primary result

With eight registers, the hybrid reduced executed MIPS instructions relative to local scheduling by **3.63% on average per kernel** (median 1.38%). The descriptive 95% kernel bootstrap interval was 1.06% to 6.92%. Of 13 kernels, 7 improved, 6 tied and 0 regressed.

The exact two-sided sign test gave p = 0.0156 on 7 non-tied kernel means.
The sign test assumes independent win/loss signs under the null. Related linear algebra kernels may violate this assumption. The bootstrap describes sensitivity to kernel selection. Neither establishes generalization to arbitrary programs.

Mean paired reductions by round were 3.10%, 4.12%, 3.66% (sample SD 0.51 percentage points). Positive means fewer instructions.

At eight registers the total executed count fell by 3.26% relative to scheduling and 6.63% relative to traditional optimization. Emitted spill operations fell by 1.58% relative to scheduling. Suite totals weight larger kernels more heavily than the primary estimate.

Exploratory sensitivity check — removing the largest gain (syrk) leaves a mean paired reduction of 2.39%. The primary result includes every kernel.

## Eight-register outcomes

Counts are per kernel, averaged over three trials. The last column is the change from local scheduling to hybrid.

| Kernel | Traditional | Schedule | Gated Gemini | Hybrid | Change |
|---|---:|---:|---:|---:|---:|
| 2mm | 517.0 | 513.0 | 503.0 | 500.3 | 2.47% |
| 3mm | 558.0 | 556.0 | 506.7 | 506.0 | 8.99% |
| atax | 165.0 | 151.0 | 165.0 | 151.0 | 0.00% |
| bicg | 231.0 | 201.0 | 231.0 | 201.0 | 0.00% |
| doitgen | 409.0 | 409.0 | 409.0 | 409.0 | 0.00% |
| gemm | 338.0 | 319.0 | 338.0 | 313.7 | 1.67% |
| gemver | 506.0 | 471.0 | 506.0 | 471.0 | 0.00% |
| gesummv | 223.0 | 223.0 | 223.0 | 223.0 | 0.00% |
| mvt | 201.0 | 193.0 | 195.0 | 185.0 | 4.15% |
| symm | 385.0 | 351.0 | 385.0 | 351.0 | 0.00% |
| syr2k | 388.0 | 386.0 | 382.7 | 380.7 | 1.38% |
| syrk | 233.0 | 233.0 | 198.0 | 190.0 | 18.45% |
| trmm | 93.0 | 93.0 | 83.7 | 83.7 | 10.04% |

## Static costs and executed instructions

Suite totals are averaged over rounds. Peak is the mean per kernel. Spill operations are emitted stores and reloads, counted once each. Assembly counts include pseudo-instructions. MARS counts executed basic instructions.

| Arm | Peak | Slots | Stores | Reloads | Static MIPS | Executed MIPS |
|---|---:|---:|---:|---:|---:|---:|
| traditional | 16.92 | 122.00 | 158.00 | 295.00 | 2176.00 | 4247.00 |
| schedule | 16.46 | 116.00 | 134.00 | 289.00 | 2113.00 | 4099.00 |
| verified_only | 16.92 | 120.67 | 156.67 | 296.33 | 2107.00 | 4109.33 |
| ai | 16.92 | 121.00 | 152.67 | 293.00 | 2120.33 | 4126.00 |
| compare | 16.46 | 115.00 | 129.33 | 287.00 | 2062.67 | 3988.00 |
| hybrid | 16.46 | 115.00 | 129.33 | 287.00 | 2051.33 | 3965.33 |

## Register budget sensitivity

Every budget reuses the eight-register responses. Changes in these secondary outcomes reflect the allocator and selection policy. This experiment does not vary the model prompt between budgets.

| Registers | Traditional | Schedule | Gated Gemini | Hybrid | Mean hybrid reduction vs schedule |
|---|---:|---:|---:|---:|---:|
| 4 | 5360.0 | 5302.0 | 5221.7 | 5168.3 | 2.31% |
| 8 | 4247.0 | 4099.0 | 4126.0 | 3965.3 | 3.63% |
| 12 | 3450.0 | 3290.0 | 3319.3 | 3150.0 | 5.04% |
| 16 | 2843.0 | 2675.0 | 2715.7 | 2552.3 | 4.52% |

## Request and verification audit

- 39 trial slots, 39 distinct response IDs, 39 complete proposals, 39 passed verification and 0 failed verification.
- 21 complete responses repeated the input TAC. 6 kernels had multiple distinct proposals. 5 had varying hybrid instruction counts across rounds.
- Recorded HTTP errors across all attempts including retries: 2.
- Provider records include 39 gemini-3.5-flash-lite.
- Hybrid selections at eight registers included 17 scheduler, 5 gemini, 7 traditional, 10 combined.
- Estimated standard text cost was USD 0.08169 for 39 priced responses. Actual billing depends on the account.

## Interpretation and limits

All selected outputs matched native C on these fixed inputs. MARS execution counts were never used to choose the winner. Gemini proposals that failed verification or were unavailable fell back to local alternatives. The hybrid chooses among traditional, scheduled, verified Gemini and scheduled Gemini TAC using the static gate. Control-flow verification is bounded. The prompt, verifier and cost gate were fixed before generation.

These are 13 derived kernels from one suite. MiniC uses scalarized, unrolled dimension-two integer kernels, two invocations and fixed input values. Results include initialization and printing. They are not official PolyBench scores, wall-clock speedups or comparisons with an optimizing native compiler.

The primary analysis averages three paired percentages per kernel and then weights kernels equally. Intervals use 20,000 whole-kernel bootstrap resamples with seed 314159. Secondary comparisons are descriptive.

[Protocol](PLAN.md) · [Source provenance and commands](README.md) · [All measurements](run/measurements.csv) · [Provider records](run/) · [Trial summary](run/paired.csv)
