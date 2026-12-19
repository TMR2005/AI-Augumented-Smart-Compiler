"""Compute paired effects with each program receiving equal weight."""
import argparse
import csv
import json
import random
from collections import Counter
from statistics import mean, median, stdev

from pathlib import Path

from benchmarks.holdout.study import HERE

POLICIES = ["traditional", "normal", "benchmark"]


def interval(values):
    rng = random.Random(314159)
    estimates = sorted(sum(rng.choices(values, k=len(values))) / len(values)
                       for _ in range(20000))
    return estimates[499], estimates[19499]


def summarize(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    names = sorted(manifest["references"])
    rounds = range(1, manifest["repeats"] + 1)
    keys = [(p, r) for p in names for r in rounds]
    with (folder / "measurements.csv").open() as f:
        records = list(csv.DictReader(f))
    rows = {(row["program"], int(row["repeat"]), row["variant"]): row for row in records}
    if len(records) != 4 * len(keys) or len(rows) != len(records):
        raise ValueError("Missing or duplicate trial")
    calls = {}
    for p, r in keys:
        calls[p, r] = json.loads((folder / f"{r}-{p}.json").read_text())
        base = manifest["references"][p]["base"]
        for variant in POLICIES:
            item = rows[p, r, variant]
            if item["correctness"] != "pass" or item["output"] != base["output"]:
                raise ValueError(f"Wrong selected output for {p}")
            source = "candidate" if item["decision"] == "accepted" else "traditional"
            for field in ["peak", "slots", "stores", "reloads", "static_mips", "executed_mips"]:
                if item[field] != rows[p, r, source][field]:
                    raise ValueError(f"Selection mismatch for {p}")
    ids = [c["response_id"] for c in calls.values() if c.get("response_id")]
    models = Counter(c.get("model") or "unavailable" for c in calls.values())

    def count(p, r, variant, field="executed_mips"):
        return int(rows[p, r, variant][field])

    def reduction(p, r, variant):
        return 100 * (1 - count(p, r, variant) / count(p, r, "traditional"))

    def decisions(variant):
        c = Counter(rows[p, r, variant]["decision"] for p, r in keys)
        return ", ".join(f"{n} {k}" for k, n in sorted(c.items()))

    lines = [
        "# Repeated Gemini evaluation on held-out MiniC programs", "",
        f"{len(names)} new programs × {len(rounds)} rounds. All selected outputs matched the C references. "
        "The traditional result for each program is deterministic and was reused across rounds.", "",
        "## Executed MIPS instructions", "",
        "Normal models the compiler’s pressure threshold and static gate using the direct Gemini responses. "
        "Benchmark considers all programs and adds the MARS execution veto. Positive reductions mean fewer instructions.", "",
        "| Policy | Mean paired reduction | 95% bootstrap interval | Median | Fewer / equal / more instructions |",
        "|---|---:|---:|---:|---:|",
    ]
    for v in POLICIES[1:]:
        effects = [mean(reduction(p, r, v) for r in rounds) for p in names]
        lo, hi = interval(effects)
        wins = sum(x > 0 for x in effects)
        losses = sum(x < 0 for x in effects)
        lines.append(f"| {v} | {mean(effects):.2f}% | {lo:.2f}% to {hi:.2f}% | {median(effects):.2f}% "
                     f"| {wins} / {len(names)-wins-losses} / {losses} |")
    lines.extend(["", "## Measurements per complete suite", "",
                  "Values are totals averaged across rounds except for peak, which is the mean per program. "
                  "Spill counts measure emitted instructions. They do not include repeated execution in loops.", "",
                  "| Metric | Traditional | Normal | Benchmark |", "|---|---:|---:|---:|"])
    for field in ["peak", "slots", "stores", "reloads", "static_mips", "executed_mips"]:
        values = [sum(count(p, r, v, field) for p, r in keys) /
                  (len(keys) if field == "peak" else len(rounds)) for v in POLICIES]
        lines.append(f"| {field} | " + " | ".join(f"{x:.2f}" for x in values) + " |")
    spill_deltas = []
    for p in names:
        spill_deltas.append(mean(
            sum(count(p, r, "traditional", k) - count(p, r, "normal", k)
                for k in ("stores", "reloads")) for r in rounds))
    lo, hi = interval(spill_deltas)
    lines.extend(["", f"Normal policy saved a mean of {mean(spill_deltas):.2f} emitted spill operations per program "
                  f"(exploratory 95% program bootstrap interval {lo:.2f} to {hi:.2f}).",
                  "", "## Variability between rounds", "",
                  "| Policy | Mean paired reduction in each round | Sample SD (percentage points) |",
                  "|---|---|---:|"])
    for v in POLICIES[1:]:
        changes = [mean(reduction(p, r, v) for p in names) for r in rounds]
        rates = ", ".join(f"{x:.2f}%" for x in changes)
        lines.append(f"| {v} | {rates} | {stdev(changes):.2f} |")
    lines.extend(["", "## Program details", "",
                  "Each sequence shows executed instructions in round order. Distinct rewrites count unique returned TAC strings, including unchanged code.", "",
                  "| Program | Peak | Traditional | Normal | Benchmark | Distinct rewrites |",
                  "|---|---:|---:|---|---|---:|"])
    for p in names:
        distinct = {calls[p, r].get("candidate") for r in rounds} - {None}
        sequences = [", ".join(str(count(p, r, v)) for r in rounds) for v in POLICIES[1:]]
        lines.append(f"| {p} | {count(p, 1, 'traditional', 'peak')} | {count(p, 1, 'traditional')} "
                     f"| {sequences[0]} | {sequences[1]} | {len(distinct)} |")
    status = Counter(rows[p, r, "candidate"]["correctness"] for p, r in keys)
    available = {p: [r for r in rounds if calls[p, r].get("candidate")] for p in names}
    repeated = [p for p in names if len(available[p]) >= 2]
    varied = [p for p in repeated if len({calls[p, r]["candidate"] for r in available[p]}) > 1]
    coverage = [sum(r in available[p] for p in names) for r in rounds]
    lines.extend(["", "## Coverage and repeatability", "",
                  f"Completed responses per round were {', '.join(map(str, coverage))} of {len(names)}. "
                  f"{len(repeated)} programs received at least two responses. "
                  f"{len(varied)} of those programs had different TAC across responses. "
                  "Round differences include availability effects. Missing responses are traditional fallbacks in the primary analysis.", "",
                  "| Program with repeats | Completed rounds | Normal executed range | Benchmark executed range |",
                  "|---|---|---|---|"])
    for p in repeated:
        ranges = []
        for v in POLICIES[1:]:
            counts = [count(p, r, v) for r in available[p]]
            ranges.append(f"{min(counts)}–{max(counts)}")
        lines.append(f"| {p} | {', '.join(map(str, available[p]))} | {ranges[0]} | {ranges[1]} |")
    lines.extend(["", "## Audit", "",
                  f"- Model versions reported by Google include {dict(models)}. The records contain {len(set(ids))} distinct response IDs.",
                  f"- Raw candidate checks returned {dict(status)}.",
                  f"- Normal policy recorded {decisions('normal')}.",
                  f"- Benchmark policy recorded {decisions('benchmark')}.", "",
                  "## Scope and uncertainty", "",
                  "The primary estimate averages the three paired percentage changes within each program, then weights programs equally. "
                  "The percentile interval resamples whole programs with replacement 20,000 times using seed 314159. "
                  "It describes sensitivity to the program mix. Three calls at temperature zero do not represent three independent workloads. "
                  "These programs were authored for this study and were held out from prompt development. They are not an external random sample. "
                  "No inference about training-set membership, population-wide significance or wall-clock speed follows. "
                  "The benchmark veto rules out observed execution regressions by construction. The normal policy has no such veto.", "",
                  "[Plan](PLAN.md) · [Programs](programs/) · [Trial data](run/measurements.csv) · [Frozen inputs](run/manifest.json)", ""])
    if folder.parent.name == "supplement":
        lines.insert(2, "Supplementary analysis only. The 30 original responses were retained and six unavailable calls were retried. See the [original analysis](../report.md).\n")
        lines[-2] = lines[-2].replace("(PLAN.md)", "(../PLAN.md)").replace("(programs/)", "(../programs/)")
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "run")
    args = parser.parse_args()
    text = summarize(args.out)
    (args.out.parent / "report.md").write_text(text)
    print(text)
