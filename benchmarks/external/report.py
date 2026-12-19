"""Paired evaluation of the external kernels. Reads measurements only."""
import argparse
import csv
import json
from collections import Counter
from math import comb
from pathlib import Path
from statistics import mean, median, stdev

from benchmarks.ablation import ARMS
from benchmarks.external.adapt import HERE
from benchmarks.holdout.report import interval


def sign_test(differences):
    """Two-sided exact binomial tail after dropping ties."""
    wins = sum(d > 0 for d in differences)
    losses = sum(d < 0 for d in differences)
    n = wins + losses
    if not n:
        return None
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1))
    return min(1.0, 2 * tail / 2**n)


def load(folder):
    manifest = json.loads((folder / "manifest.json").read_text())
    names = sorted(manifest["references"])
    rounds = range(1, 1 + manifest["repeats"])
    budgets = manifest["budgets"]
    with (folder / "measurements.csv").open() as f:
        rows = list(csv.DictReader(f))
    data = {(r["program"], int(r["repeat"]), int(r["registers"]), r["arm"]): r for r in rows}
    if len(rows) != len(data) or len(rows) != len(names)*len(rounds)*len(budgets)*len(ARMS):
        raise ValueError("Incomplete or duplicated trials")
    calls = {}
    for name in names:
        ref = manifest["references"][name]["base"]
        for r in rounds:
            calls[name, r] = json.loads((folder / f"{r}-{name}.json").read_text())
            for b in budgets:
                for arm in ARMS:
                    row = data[name, r, b, arm]
                    if row["output"] != ref["output"] or int(row["executed_mips"]) <= 0:
                        raise ValueError(f"Invalid outcome for {name}/{r}/{b}/{arm}")
                    if row["selected"] in ("gemini", "combined") and row["verified"] != "True":
                        raise ValueError("Unverified selection")
                    if arm == "traditional" and b == 8 and int(row["executed_mips"]) != ref["executed_mips"]:
                        raise ValueError("Changed baseline")
    return names, rounds, budgets, data, calls


def report(folder):
    names, rounds, budgets, data, calls = load(folder)

    def value(name, r, arm, b=8, metric="executed_mips"):
        row = data[name, r, b, arm]
        if metric == "spill_ops":
            return int(row["stores"]) + int(row["reloads"])
        return int(row[metric])

    def change(name, r, control="schedule", b=8):
        return 100 * (1 - value(name, r, "hybrid", b) / value(name, r, control, b))

    def effects(control="schedule", b=8):
        return [mean(change(n, r, control, b) for r in rounds) for n in names]

    def suite(arm, b=8, metric="executed_mips"):
        return sum(value(n, r, arm, b, metric) for n in names for r in rounds) / len(rounds)

    primary = effects()
    lo, hi = interval(primary)
    p = sign_test(primary)
    wins = sum(x > 0 for x in primary)
    losses = sum(x < 0 for x in primary)
    rates = [mean(change(n, r) for n in names) for r in rounds]
    most = primary.index(max(primary))
    without_best = mean(primary[:most] + primary[most+1:])
    spill_delta = 1 - suite("hybrid", metric="spill_ops") / suite("schedule", metric="spill_ops")
    lines = [
        "# Phase 6 · PolyBench/C-derived external evaluation", "",
        "## Primary result", "",
        f"With eight registers, the hybrid reduced executed MIPS instructions relative to local scheduling "
        f"by **{mean(primary):.2f}% on average per kernel** (median {median(primary):.2f}%). "
        f"The descriptive 95% kernel bootstrap interval was {lo:.2f}% to {hi:.2f}%. "
        f"Of {len(names)} kernels, {wins} improved, {len(names)-wins-losses} tied and {losses} regressed.", "",
        (f"The exact two-sided sign test gave p = {p:.4f} on {wins+losses} non-tied kernel means."
         if p is not None else "The sign test is undefined because every kernel tied."),
        "The sign test assumes independent win/loss signs under the null. Related linear algebra kernels may violate "
        "this assumption. The bootstrap describes sensitivity to kernel selection. Neither establishes generalization to arbitrary programs.", "",
        "Mean paired reductions by round were " + ", ".join(f"{v:.2f}%" for v in rates)
        + f" (sample SD {stdev(rates):.2f} percentage points). Positive means fewer instructions.", "",
        f"At eight registers the total executed count fell by {1-suite('hybrid')/suite('schedule'):.2%} relative to scheduling "
        f"and {1-suite('hybrid')/suite('traditional'):.2%} relative to traditional optimization. "
        f"Emitted spill operations fell by {spill_delta:.2%} relative to scheduling. "
        "Suite totals weight larger kernels more heavily than the primary estimate.", "",
        f"Exploratory sensitivity check — removing the largest gain ({names[most]}) leaves a mean paired reduction of "
        f"{without_best:.2f}%. The primary result includes every kernel.", "",
        "## Eight-register outcomes", "",
        "Counts are per kernel, averaged over three trials. The last column is the change from local scheduling to hybrid.", "",
        "| Kernel | Traditional | Schedule | Gated Gemini | Hybrid | Change |", "|---|---:|---:|---:|---:|---:|",
    ]
    for n, effect in zip(names, primary):
        nums = [mean(value(n, r, arm) for r in rounds) for arm in ("traditional", "schedule", "ai", "hybrid")]
        lines.append(f"| {n} | " + " | ".join(f"{v:.1f}" for v in nums) + f" | {effect:.2f}% |")
    lines += ["", "## Static costs and executed instructions", "",
              "Suite totals are averaged over rounds. Peak is the mean per kernel. Spill operations are emitted stores and reloads, "
              "counted once each. Assembly counts include pseudo-instructions. MARS counts executed basic instructions.", "",
              "| Arm | Peak | Slots | Stores | Reloads | Static MIPS | Executed MIPS |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for arm in ARMS:
        nums = [suite(arm, metric="peak")/len(names)] + [
            suite(arm, metric=k) for k in ("slots", "stores", "reloads", "static_mips", "executed_mips")]
        lines.append(f"| {arm} | " + " | ".join(f"{v:.2f}" for v in nums) + " |")
    lines += ["", "## Register budget sensitivity", "",
              "Every budget reuses the eight-register responses. Changes in these secondary outcomes reflect the allocator and "
              "selection policy. This experiment does not vary the model prompt between budgets.", "",
              "| Registers | Traditional | Schedule | Gated Gemini | Hybrid | Mean hybrid reduction vs schedule |",
              "|---|---:|---:|---:|---:|---:|"]
    for b in budgets:
        nums = [suite(a, b) for a in ("traditional", "schedule", "ai", "hybrid")]
        lines.append(f"| {b} | " + " | ".join(f"{v:.1f}" for v in nums) + f" | {mean(effects(b=b)):.2f}% |")
    lines += ["", "## Request and verification audit", ""]
    models = Counter(c.get("model", "unavailable") for c in calls.values())
    ids = {c["response_id"] for c in calls.values() if c.get("response_id")}
    passed = sum(data[n, r, 8, "ai"]["verified"] == "True" for n, r in calls)
    complete = sum(bool(c.get("candidate")) for c in calls.values())
    selected = Counter(data[n, r, 8, "hybrid"]["selected"] for n, r in calls)
    references = json.loads((folder / "manifest.json").read_text())["references"]
    unchanged = sum(bool(c.get("candidate")) and c["candidate"].strip() == references[n]["tac"].strip()
                    for (n, _), c in calls.items())
    variable = sum(len({calls[n, r]["candidate"] for r in rounds if calls[n, r].get("candidate")}) > 1
                   for n in names)
    numerical = sum(len({value(n, r, "hybrid") for r in rounds}) > 1 for n in names)
    retries = sum(len(c.get("http_errors", [])) for c in calls.values())
    cost = [c["estimated_usd"] for c in calls.values() if c.get("estimated_usd") is not None]
    lines += [f"- {len(calls)} trial slots, {len(ids)} distinct response IDs, {complete} complete proposals, "
              f"{passed} passed verification and {complete-passed} failed verification.",
              f"- {unchanged} complete responses repeated the input TAC. {variable} kernels had multiple distinct proposals. "
              f"{numerical} had varying hybrid instruction counts across rounds.",
              f"- Recorded HTTP errors across all attempts including retries: {retries}.",
              "- Provider records include " + ", ".join(f"{v} {k}" for k, v in models.items()) + ".",
              "- Hybrid selections at eight registers included " + ", ".join(f"{v} {k}" for k, v in selected.items()) + ".",
              f"- Estimated standard text cost was USD {sum(cost):.5f} for {len(cost)} priced responses. Actual billing depends on the account.",
              "", "## Interpretation and limits", "",
              "All selected outputs matched native C on these fixed inputs. MARS execution counts were never used to choose the winner. "
              "Gemini proposals that failed verification or were unavailable fell back to local alternatives. The hybrid chooses among "
              "traditional, scheduled, verified Gemini and scheduled Gemini TAC using the static gate. "
              "Control-flow verification is bounded. The prompt, verifier and cost gate were fixed before generation.", "",
              "These are 13 derived kernels from one suite. MiniC uses scalarized, unrolled dimension-two integer kernels, "
              "two invocations and fixed input values. Results include initialization and printing. They are not official PolyBench "
              "scores, wall-clock speedups or comparisons with an optimizing native compiler.", "",
              "The primary analysis averages three paired percentages per kernel and then weights kernels equally. "
              "Intervals use 20,000 whole-kernel bootstrap resamples with seed 314159. Secondary comparisons are descriptive.", "",
              "[Protocol](PLAN.md) · [Source provenance and commands](README.md) · [All measurements](run/measurements.csv) "
              "· [Provider records](run/) · [Trial summary](run/paired.csv)", ""]
    with (folder / "paired.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["kernel", "repeat", "available", "verified", "selected", "schedule", "hybrid", "reduction_pct"])
        for n, r in calls:
            row = data[n, r, 8, "hybrid"]
            writer.writerow([n, r, bool(calls[n, r].get("candidate")), row["verified"], row["selected"],
                             value(n, r, "schedule"), value(n, r, "hybrid"), f"{change(n, r):.6f}"])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=HERE / "run")
    args = parser.parse_args()
    text = report(args.out)
    (args.out.parent / "report.md").write_text(text)
    print(text)
