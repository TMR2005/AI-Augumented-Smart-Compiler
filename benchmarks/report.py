"""Summarize a completed paired Gemini run using only the saved CSV."""
import csv

from benchmarks.run import EXPECTED, HERE

METRICS = {
    "peak": "Mean per-program peak",
    "slots": "Spill slots",
    "stores": "Spill stores",
    "reloads": "Reloads",
    "static_mips": "Static MIPS instructions",
    "executed_mips": "Executed MIPS instructions",
}


def read_pairs(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    for name, expected in EXPECTED.items():
        base, candidate, selected = [row for row in rows if row["program"] == name]
        if base["mode"] != "traditional" or selected["mode"] != candidate["mode"] + "-selected":
            raise ValueError(f"Unexpected order for {name}")
        chosen = candidate if selected["gate"] == "accepted" else base
        if any(chosen[field] != selected[field] for field in METRICS):
            raise ValueError(f"Selection mismatch for {name}")
        for row in (base, selected):
            if row["correctness"] != "pass" or list(map(int, row["output"].split())) != expected:
                raise ValueError(f"Incorrect output for {name}")
        yield base, candidate, selected


def report(pairs, first):
    accepted = sum(s["gate"] == "accepted" for _, _, s in pairs)
    lines = [
        "# Gemini Flash-Lite on the expanded suite", "",
        f"The gate accepted {accepted} of {len(pairs)} candidates. All selected outputs matched "
        "the references. Each program ran once per measured variant.", "",
        "| Metric | Traditional | Selected | Reduction |",
        "|---|---:|---:|---:|",
    ]
    for field, title in METRICS.items():
        before, after = (sum(int(p[i][field]) for p in pairs) for i in (0, 2))
        if field == "peak":
            before, after = before / len(pairs), after / len(pairs)
        change = f"{1 - after / before:.1%}" if before else "—"
        lines.append(f"| {title} | {before} | {after} | {change} |")
    lines += [
        "", "## Prompt comparison", "",
        "The first expanded pass used general scheduling guidance. The second listed "
        "required user destinations for each program. Both columns include traditional fallbacks.", "",
        "| Metric | First pass | Revised request |",
        "|---|---:|---:|",
    ]
    for title, metric in [
        ("Accepted", lambda r: r["gate"] == "accepted"),
        ("Verification fallbacks", lambda r: r["gate"] == "fallback_verification"),
        ("Spill operations", lambda r: int(r["stores"]) + int(r["reloads"])),
        ("Executed instructions", lambda r: int(r["executed_mips"])),
    ]:
        a, b = (sum(metric(s) for _, _, s in run) for run in (first, pairs))
        lines.append(f"| {title} | {a} | {b} |")
    lines += [
        "", "## Program results", "",
        "Arrows show traditional → selected. Spill operations count emitted stores and reloads. "
        "The raw column shows executed instructions before the performance gate.", "",
        "| Program | Peak | Slots | Spill operations | Raw executed | Executed | Decision |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for base, raw, selected in pairs:
        def delta(*fields):
            return " → ".join(str(sum(int(row[k]) for k in fields)) for row in (base, selected))
        lines.append(f"| {base['program']} | {delta('peak')} | {delta('slots')} | "
                     f"{delta('stores', 'reloads')} | {raw['executed_mips'] or '—'} | "
                     f"{delta('executed_mips')} | {selected['gate']} |")
    lines += [
        "", "## Interpretation", "",
        "The benchmark requests all cases and vetoes increases in MARS instruction counts. "
        "Normal compilation requests rewrites only above eight live values and uses static checks. "
        "These fixed examples emphasize register pressure. Counts do not measure elapsed time, "
        "API costs or dynamic spill traffic. The earlier four-case run used a different prompt "
        "and a moving model alias, so this comparison cannot isolate the effect of the prompt.", "",
        "[Full measurements](gemini-expanded.csv) · [Saved TAC](gemini-expanded/) · "
        "[Method and commands](README.md)", "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    text = report(list(read_pairs(HERE / "gemini-expanded.csv")),
                  list(read_pairs(HERE / "first-pass/gemini-expanded.csv")))
    (HERE / "expanded.md").write_text(text)
    print(text)
