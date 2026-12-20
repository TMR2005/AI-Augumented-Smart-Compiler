"""Generate the classroom comparison from completed prompt trials, offline."""
import csv
from pathlib import Path
from benchmarks.prompts import OUT, STRATEGIES, complete_groups


def total(rows, key):
    return sum(int(r[key]) for r in rows)


def outcome(groups, control):
    differences = [int(g[control]["executed_mips"]) - int(g["adaptive"]["executed_mips"])
                   for g in groups]
    return (sum(d > 0 for d in differences), differences.count(0), sum(d < 0 for d in differences))


def report(rows):
    groups = complete_groups(rows)
    if not groups:
        raise ValueError("No complete prompt comparisons")
    names = sorted({g["adaptive"]["program"] for g in groups})
    models = sorted({g["adaptive"]["model"] for g in groups})
    lines = [
        "# Gemini prompt comparison",
        "",
        f"Compared {len(names)} MiniC programs in {len(groups)} matched program, budget and trial combinations "
        f"using {', '.join(models)}. The tables cover {len(groups)*3} measurements. "
        f"Excluded {len(rows)-3*len(groups)} unmatched rows.",
        "",
        "Each strategy gets a fresh request with the same traditionally optimized TAC for each combination. "
        "The backend uses the actual register budget for every strategy. Fixed always describes eight registers. "
        "Budget-aware names the actual budget. Adaptive also supplies the traditional costs and changes the optimization priorities.",
        "",
        "## Selected programs",
        "",
        "All runs use hybrid selection. A rejected proposal can fall back to traditional compilation or local scheduling. "
        "Verified counts proposals that passed correctness checks. AI selected counts direct or locally scheduled AI wins. "
        "MARS output checks compare the final program with the expected output for that input.",
        "",
        "| Prompt | Mean peak | Slots | Stores | Reloads | Spill traffic | Static MIPS | Executed MIPS | Verified | AI selected | MARS matches |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in STRATEGIES:
        subset = [g[s] for g in groups]
        n = len(subset)
        stores, reloads = total(subset, "stores"), total(subset, "reloads")
        verified = sum(str(r["verified"]) == "True" for r in subset)
        selected = sum(r["selected"] in ("ai", "hybrid") for r in subset)
        lines.append(f"| {s} | {total(subset, 'peak')/n:.2f} | {total(subset,'slots')} | "
                     f"{stores} | {reloads} | {stores+reloads} | {total(subset, 'static_mips')} | "
                     f"{total(subset, 'executed_mips')} | {verified}/{n} | {selected}/{n} | {n}/{n} |")
    lines += [
        "",
        "## Executed MIPS by register budget",
        "",
        "Positive savings mean adaptive used fewer instructions. Totals give more weight to longer runs.",
        "",
        "| Registers | Comparisons | Fixed | Budget-aware | Adaptive | Savings vs fixed | Savings vs budget-aware |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for budget in ("4", "8", "12", "16", "All"):
        matches = [g for g in groups if budget == "All" or g["fixed"]["registers"] == budget]
        if not matches:
            continue
        fixed, aware, adaptive = [total([g[s] for g in matches], "executed_mips") for s in STRATEGIES]
        lines.append(f"| {budget} | {len(matches)} | {fixed} | {aware} | {adaptive} | "
                     f"{1-adaptive/fixed:+.2%} | {1-adaptive/aware:+.2%} |")
    lines += [""]
    for s in STRATEGIES[:2]:
        wins, ties, losses = outcome(groups, s)
        lines += [f"- Against {s}, adaptive used fewer instructions in {wins} comparisons, "
                  f"tied in {ties} and used more in {losses}."]
    lines += [
        "",
        "## Program totals across matched budgets",
        "",
        "| Program | Comparisons | Fixed | Budget-aware | Adaptive |",
        "|---|---:|---:|---:|---:|",
    ]
    for name in names:
        matches = [g for g in groups if g["adaptive"]["program"] == name]
        counts = [total([g[s] for g in matches], "executed_mips") for s in STRATEGIES]
        lines.append(f"| {name} | {len(matches)} | " + " | ".join(map(str, counts)) + " |")
    lines += [
        "",
        "## Interpretation",
        "",
        "At eight registers fixed and budget-aware use identical prompts. Differences there illustrate response variation. "
        "These runs measure the combined effect of adaptive priorities and feedback. They cannot separate the two effects. "
        "A single round on previously examined programs cannot establish a general speedup. "
        "Executed instruction counts exclude API and compiler time. Spill counts are static stores and reloads.",
        "",
        "[Raw measurements](prompts.csv) · [Benchmark runner](prompts.py)",
    ]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    with OUT.open() as stream:
        text = report(list(csv.DictReader(stream)))
    Path(__file__).with_name("prompts.md").write_text(text)
