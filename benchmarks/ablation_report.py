"""Summarize paired ablation rows without pooling repeats as independent programs."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import mean

from benchmarks.ablation import ARMS, HERE


def summarize(rows):
    grouped = defaultdict(dict)
    for row in rows:
        key = int(row["registers"]), row["program"], int(row["repeat"])
        if row["arm"] in grouped[key]:
            raise ValueError(f"Duplicate row at {key}")
        grouped[key][row["arm"]] = row
    budgets = sorted({k[0] for k in grouped})
    programs = sorted({k[1] for k in grouped})
    repeats = sorted({k[2] for k in grouped})
    if not grouped or len(grouped) != len(budgets)*len(programs)*len(repeats):
        raise ValueError("Unbalanced repeated measurements")
    for trial in grouped.values():
        if set(trial) != set(ARMS) or len({r["output"] for r in trial.values()}) != 1:
            raise ValueError("Missing arm or inconsistent output")
    lines = [
        "# Phase 5 · Register budgets and ablations", "",
        f"{len(programs)} MiniC programs × {len(repeats)} recorded Gemini responses × "
        f"{len(budgets)} budgets × {len(ARMS)} arms. All selected outputs matched the C references.", "",
        "The same Gemini responses, generated with an eight-register prompt, were allocated again at each budget. "
        "This isolates backend sensitivity. It does not estimate how Gemini would respond to a new prompt at each budget. "
        "No fresh calls are required. The inputs come from the earlier held-out study and have since been inspected.", "",
        "## Executed MIPS instructions", "",
        "Each number is a suite total averaged across rounds. The last column compares suite totals at the same budget.", "",
        "| Registers | Traditional | Schedule | Verified only | Gated Gemini | Compare | Hybrid | Hybrid reduction |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    detail = []
    effects = []
    for budget in budgets:
        trials = [g for (n, _, _), g in grouped.items() if n == budget]
        def total(arm, field):
            return sum(int(g[arm][field]) for g in trials) / len(repeats)
        executed = [total(a, "executed_mips") for a in ARMS]
        counts = " | ".join(f"{x:,.1f}" for x in executed)
        lines.append(f"| {budget} | {counts} | {1-executed[-1]/executed[0]:.1%} |")
        for arm in ARMS:
            peak = total(arm, "peak") / len(programs)
            numbers = [total(arm, k) for k in ("slots", "stores", "reloads", "static_mips")]
            detail.append(f"| {budget} | {arm} | {peak:.2f} | " +
                          " | ".join(f"{x:.1f}" for x in numbers) + " |")
        changes = []
        for name in programs:
            changes.append(mean(int(grouped[budget, name, r]["compare"]["executed_mips"]) -
                                int(grouped[budget, name, r]["hybrid"]["executed_mips"]) for r in repeats))
        selected = sum(g["hybrid"]["selected"] == "combined" for g in trials)
        effects.append(f"| {budget} | {selected}/{len(trials)} | {sum(x>0 for x in changes)} | "
                       f"{changes.count(0)} | {sum(x<0 for x in changes)} | {sum(changes):.1f} |")
    lines += ["", "## What the extra scheduler pass contributed", "",
              "Compare and hybrid use the same local winner and the same verified model response. "
              "Only hybrid can also choose a scheduled version of the response. Program counts use the mean over repeats.", "",
              "| Registers | Combined selected | Fewer instructions | Equal | More | Suite instructions saved |",
              "|---:|---:|---:|---:|---:|---:|", *effects,
              "", "## Allocation and code size", "",
              "Peak is the mean maximum live count per program. Remaining columns are suite totals averaged over rounds. "
              "Stores and reloads count emitted instructions once, independent of loop iterations.", "",
              "| Registers | Arm | Peak | Slots | Stores | Reloads | Static MIPS |",
              "|---:|---|---:|---:|---:|---:|---:|", *detail, "",
              "## Selection rules", "",
              "- **Traditional** uses C optimization and the graph-coloring allocator.",
              "- **Schedule** adds the local scheduler, retaining a static improvement.",
              "- **Verified only** uses every correctness-checked Gemini proposal without a cost gate. This is experimental only.",
              "- **Gated Gemini** compares that proposal against traditional using the static cost gate.",
              "- **Compare** takes the schedule winner first, then challenges it with the verified proposal.",
              "- **Hybrid** additionally schedules the verified proposal and tests it against the compare winner.",
              "", "A static improvement must reduce at least one of peak, slots, stores, reloads or static instructions "
              "without increasing any of them. Ties keep the incumbent. The benchmark never uses MARS execution counts to choose a winner. "
              "A verification failure leaves the local result intact. The CSV verification columns describe the shared Gemini input. "
              "The gate column describes each arm’s last decision. Identical assembly is simulated once and checked against each expected output. "
              "The results measure instruction counts rather than elapsed execution time or API overhead.", "",
              "[Measurements](ablation.csv) · [Run instructions](README.md) · [Original study](holdout/supplement/report.md)", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=HERE / "ablation.csv")
    args = parser.parse_args()
    with args.input.open() as stream:
        report = summarize(csv.DictReader(stream))
    args.input.with_suffix(".md").write_text(report)
