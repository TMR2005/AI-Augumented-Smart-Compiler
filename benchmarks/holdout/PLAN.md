# Held-out evaluation plan

Freeze the 12 programs in programs/, existing Gemini prompt, generation settings, verifier and backend before the first request. These are newly authored MiniC programs outside the development suite, not an external random sample. No tuning or replacing programs after seeing responses.

Compile each program as C with a print wrapper for an independent expected output. Compare each traditional build to the same expected output in MARS. Issue three separate Gemini Flash-Lite Latest requests per program at temperature zero in three seeded shuffled rounds. Save responses, including unchanged and rejected outputs. Include failed calls as traditional fallbacks and report them separately. No best-of-three selection.

Primary outcome is mean per-program percentage reduction in executed MIPS instructions with the ordinary compiler policy (request only when peak exceeds eight and apply the static gate). Measure accepted candidates in MARS even when slower. Secondary outcomes include spill traffic, peak live values, static instructions, candidate correctness and the existing all-case benchmark gate with its execution veto. All programs are queried to measure both policies. For the primary policy ignore the model below the threshold. A wrong selected execution invalidates the primary performance claim.

Average repeats within each program first. Resample 12 program means with replacement 20,000 times for descriptive 95% percentile intervals (seed 314159). Report per-round results and variability. Do not treat repeats as independent programs. Gate-enforced improvements, nonrandom selection and fixed inputs preclude population-level significance claims.
