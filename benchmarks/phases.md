# Scheduling, AI verification and compilation overhead

## Same-input comparison

[Current measurements](holdout/current-comparison.csv) · [Recorded Gemini responses](holdout/supplement/run/) · [Local CLI measurements](schedule-overhead.csv)

All 12 native C reference outputs, traditional TAC and baseline MARS metrics matched the archived references. Both alternatives start with traditional TAC and use the same static gate. The AI arm considers all programs, without the normal pressure threshold or a MARS performance veto. A rejected proposal counts as traditional. The scheduler is deterministic and its result is repeated for pairing. The AI arm averages three recorded responses per program. This is a new analysis of existing inputs and responses, not another independent sample.

| Per-suite metric | Traditional | Local scheduler | Gemini |
|---|---:|---:|---:|
| Mean peak live values | 8.42 | 7.75 | 7.75 |
| Spill slots | 26 | 19 | 19.67 |
| Emitted spill stores | 49 | 35 | 41.33 |
| Emitted reloads | 82 | 56 | 63 |
| Static assembly instructions | 978 | 912 | 896.67 |
| Executed MIPS instructions | 5,734 | 5,205 | 5,115.33 |

The scheduler emitted 91 spill operations per suite versus Gemini's 104.33. Gemini averaged 1.72% fewer executed instructions than scheduling. Results varied by program. For example, the scheduler used 175 instructions on polynomial versus Gemini's 289.33. On interpolation the scheduler used 853 versus Gemini's 555.33. These are instruction counts, not hardware times.

Across the full 22-program local check, the static gate accepted 11 schedules. Executed instructions fell from 7,833 to 6,638. All selected outputs matched the references.

## Live CLI measurements

[AI mode](ai-overhead.csv) · [Comparison mode](compare-overhead.csv)

One warm-up per build preceded the timed compiler processes. The timer excludes MARS, which ran separately to check output and count instructions. Each timed command includes process startup. These single runs illustrate overhead, with no claim of stable latency.

| Development case | Traditional executed | Scheduler executed | AI selected executed | Request ms | Input / output tokens | Estimated USD |
|---|---:|---:|---:|---:|---:|---:|
| test | 17 | 17 | 16 | 1,064 | 702 / 49 | 0.0003331 |
| hot_loop | 1,035 | 465 | 355 | 984 | 940 / 167 | 0.0006995 |
| wide_sum | 132 | 92 | 132 | 1,201 | 1,009 / 247 | 0.0009202 |

Two of three AI attempts passed both checks. The wide_sum candidate changed the PRINT sequence, so the AI arm used traditional code. Mean compiler wall time was 8.90 ms for traditional, 9.62 ms for scheduling and 1,171.60 ms for AI. A fourth request tested compare mode on hot_loop. Its AI candidate improved on the scheduler and ran in 355 instructions.

Estimates use the [Google Gemini API standard paid text rate](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) for the reported gemini-3.5-flash-lite model. The four requests total an estimated $0.0026523. Cached input and thinking tokens are counted separately. Unknown rate cards or incomplete usage yield a blank estimate. Actual billing depends on account tier and provider pricing.

## Reproduction

Run from the project root. The last two commands use Gemini quota.

```sh
python3 -B -m benchmarks.recheck
python3 -B -m benchmarks.overhead --out /tmp/local.csv
python3 -B -m benchmarks.overhead --ai test hot_loop wide_sum --out /tmp/direct.csv
python3 -B -m benchmarks.overhead --compare hot_loop --out /tmp/compare.csv
```
