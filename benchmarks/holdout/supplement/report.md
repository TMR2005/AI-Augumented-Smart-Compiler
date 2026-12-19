# Repeated Gemini evaluation on held-out MiniC programs

Supplementary analysis only. The 30 original responses were retained and six unavailable calls were retried. See the [original analysis](../report.md).

12 new programs × 3 rounds. All selected outputs matched the C references. The traditional result for each program is deterministic and was reused across rounds.

## Executed MIPS instructions

Normal models the compiler’s pressure threshold and static gate using the direct Gemini responses. Benchmark considers all programs and adds the MARS execution veto. Positive reductions mean fewer instructions.

| Policy | Mean paired reduction | 95% bootstrap interval | Median | Fewer / equal / more instructions |
|---|---:|---:|---:|---:|
| normal | 7.64% | 1.57% to 15.07% | 0.00% | 5 / 7 / 0 |
| benchmark | 10.58% | 5.09% to 17.27% | 9.51% | 9 / 3 / 0 |

## Measurements per complete suite

Values are totals averaged across rounds except for peak, which is the mean per program. Spill counts measure emitted instructions. They do not include repeated execution in loops.

| Metric | Traditional | Normal | Benchmark |
|---|---:|---:|---:|
| peak | 8.42 | 7.75 | 7.75 |
| slots | 26.00 | 19.67 | 19.67 |
| stores | 49.00 | 41.33 | 41.33 |
| reloads | 82.00 | 63.00 | 63.00 |
| static_mips | 978.00 | 906.33 | 896.67 |
| executed_mips | 5734.00 | 5193.67 | 5115.33 |

Normal policy saved a mean of 2.22 emitted spill operations per program (exploratory 95% program bootstrap interval 0.17 to 4.86).

## Variability between rounds

| Policy | Mean paired reduction in each round | Sample SD (percentage points) |
|---|---|---:|
| normal | 5.98%, 8.71%, 8.24% | 1.46 |
| benchmark | 8.46%, 12.48%, 10.79% | 2.02 |

## Program details

Each sequence shows executed instructions in round order. Distinct rewrites count unique returned TAC strings, including unchanged code.

| Program | Peak | Traditional | Normal | Benchmark | Distinct rewrites |
|---|---:|---:|---|---|---:|
| delay_line | 11 | 554 | 554, 524, 554 | 554, 524, 554 | 3 |
| digits | 5 | 129 | 129, 129, 129 | 129, 109, 109 | 2 |
| distances | 10 | 717 | 717, 717, 717 | 717, 717, 717 | 1 |
| euclid | 3 | 85 | 85, 85, 85 | 80, 80, 80 | 1 |
| interpolation | 10 | 925 | 727, 474, 465 | 727, 474, 465 | 3 |
| inventory | 12 | 892 | 892, 892, 892 | 892, 892, 892 | 1 |
| matrix | 10 | 131 | 111, 111, 111 | 111, 111, 111 | 1 |
| moments | 12 | 875 | 875, 875, 875 | 875, 875, 875 | 3 |
| polynomial | 10 | 340 | 288, 288, 292 | 288, 288, 292 | 2 |
| stencil | 10 | 456 | 366, 366, 366 | 366, 366, 366 | 1 |
| thermostat | 4 | 303 | 303, 303, 303 | 275, 275, 275 | 1 |
| triangle | 4 | 327 | 327, 327, 327 | 279, 279, 327 | 2 |

## Coverage and repeatability

Completed responses per round were 12, 12, 12 of 12. 12 programs received at least two responses. 6 of those programs had different TAC across responses. Round differences include availability effects. Missing responses are traditional fallbacks in the primary analysis.

| Program with repeats | Completed rounds | Normal executed range | Benchmark executed range |
|---|---|---|---|
| delay_line | 1, 2, 3 | 524–554 | 524–554 |
| digits | 1, 2, 3 | 129–129 | 109–129 |
| distances | 1, 2, 3 | 717–717 | 717–717 |
| euclid | 1, 2, 3 | 85–85 | 80–80 |
| interpolation | 1, 2, 3 | 465–727 | 465–727 |
| inventory | 1, 2, 3 | 892–892 | 892–892 |
| matrix | 1, 2, 3 | 111–111 | 111–111 |
| moments | 1, 2, 3 | 875–875 | 875–875 |
| polynomial | 1, 2, 3 | 288–292 | 288–292 |
| stencil | 1, 2, 3 | 366–366 | 366–366 |
| thermostat | 1, 2, 3 | 303–303 | 275–275 |
| triangle | 1, 2, 3 | 327–327 | 279–327 |

## Audit

- Model versions reported by Google include {'gemini-3.5-flash-lite': 36}. The records contain 36 distinct response IDs.
- Raw candidate checks returned {'rejected': 6, 'pass': 30}.
- Normal policy recorded 13 accepted, 7 fallback_unchanged, 4 fallback_verification, 12 skipped.
- Benchmark policy recorded 23 accepted, 7 fallback_unchanged, 6 fallback_verification.

## Scope and uncertainty

The primary estimate averages the three paired percentage changes within each program, then weights programs equally. The percentile interval resamples whole programs with replacement 20,000 times using seed 314159. It describes sensitivity to the program mix. Three calls at temperature zero do not represent three independent workloads. These programs were authored for this study and were held out from prompt development. They are not an external random sample. No inference about training-set membership, population-wide significance or wall-clock speed follows. The benchmark veto rules out observed execution regressions by construction. The normal policy has no such veto.

[Plan](../PLAN.md) · [Programs](../programs/) · [Trial data](run/measurements.csv) · [Frozen inputs](run/manifest.json)
