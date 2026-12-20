"""End-to-end MiniC measurements. Runs offline unless --ai or --compare is set."""
import argparse
import csv
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import mean

from benchmarks.run import ROOT, HERE, EXPECTED, EXTRA, run

HOLDOUT = HERE / "holdout"
CASES = {name: ((HERE / "cases" if name in EXTRA else ROOT / "examples") / (name + ".mc"), output)
         for name, output in EXPECTED.items()}
for name, ref in json.loads((HOLDOUT / "run/manifest.json").read_text())["references"].items():
    CASES[name] = (HOLDOUT / "programs" / (name + ".mc"), list(map(int, ref["base"]["output"].split())))

FIELDS = ("program mode registers selected ai_gate scheduler_gate hybrid_gate peak slots stores reloads static_mips "
          "executed_mips wall_ms compile_ms frontend_ms scheduler_ms worker_ms request_ms "
          "verification_ms verified reason model input_tokens cached_tokens output_tokens "
          "thinking_tokens estimated_usd").split()


def fields(line):
    return dict(item.split("=", 1) for item in line.split() if "=" in item)


def measure_cli(work, name, mode, registers=8, strategy=None):
    source, expected = CASES[name]
    text = source.read_text().replace("\u00a0", " ")
    if name == "loops":
        text = text.replace("int j;", "int j = 0;")
    (work / "case.mc").write_text(text)
    env = os.environ.copy()
    env.pop("MINIC_EXPORT_TAC", None)
    start = time.perf_counter()
    result = subprocess.run([work / "minic", "case.mc", "--" + mode, "--registers", str(registers)] +
                            (["--prompt", strategy] if strategy else []),
                            cwd=work, env=env,
                            capture_output=True, text=True, timeout=100, check=True)
    row = dict(program=name, mode=mode, wall_ms=round(1000*(time.perf_counter()-start), 3))
    costs = {}
    for line in result.stdout.splitlines():
        if line.startswith("COST "):
            costs[line.split()[1]] = fields(line)
        elif line.startswith("RESULT "):
            row.update(fields(line))
        elif line.startswith("AI_METRICS "):
            row.update(json.loads(line.split(" ", 1)[1]))
    if row["ai_gate"] != "skipped" and "request_ms" not in row:
        raise RuntimeError("Compiler worker did not return metrics: " + result.stderr)
    row.update(costs[row["selected"]])
    row["scheduler_gate"] = costs.get("scheduler", {}).get("gate")
    row["hybrid_gate"] = costs.get("hybrid", {}).get("gate")
    output = run("java", "-Djava.awt.headless=true", "-jar", ROOT / "examples/Mars4_5.jar",
                 "nc", "ic", "100000", work / "case.s", cwd=work)
    *printed, row["executed_mips"] = map(int, output.split())
    if printed != expected:
        raise ValueError(f"{name}/{mode}: {printed} != {expected}")
    return row


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", help="Defaults to all 22 cases")
    ai = parser.add_mutually_exclusive_group()
    ai.add_argument("--ai", action="store_true", help="Also benchmark Gemini against traditional")
    ai.add_argument("--compare", action="store_true", help="Also compare Gemini with the local winner")
    ai.add_argument("--hybrid", action="store_true", help="Also try scheduling the verified Gemini rewrite")
    parser.add_argument("--registers", type=int, choices=range(1, 17), default=8)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    names = args.cases or list(CASES)
    if not set(names) <= CASES.keys():
        parser.error("Unknown program")
    modes = ["traditional", "schedule"]
    if args.ai or args.compare or args.hybrid:
        modes.append("hybrid" if args.hybrid else "ai" if args.ai else "compare")
    target = args.out or HERE / (modes[-1] + "-overhead.csv")
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        run("make", f"BUILD_DIR={work}")
        # Exclude the OS first-launch check of the freshly linked binary.
        (work / "warmup.mc").write_text("print(1);")
        run(work / "minic", "warmup.mc", "--schedule", cwd=work)
        with target.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            for name in names:
                for mode in modes:
                    row = measure_cli(work, name, mode, args.registers)
                    rows.append(row)
                    writer.writerow(row)
                    stream.flush()
                    print(name, mode, row["selected"], row["executed_mips"], row["wall_ms"], flush=True)
    for mode in modes:
        group = [row for row in rows if row["mode"] == mode]
        print(f"{mode}: mean compiler wall time {mean(r['wall_ms'] for r in group):.3f} ms")
    if len(modes) == 3:
        calls = [r for r in rows if r["mode"] == modes[-1]]
        print(f"Accepted {sum(r['selected'] in ('ai', 'hybrid') for r in calls)}/{len(calls)} AI attempts")
        priced = [r["estimated_usd"] for r in calls if r.get("estimated_usd") is not None]
        if priced:
            print(f"Estimated standard USD {sum(priced):.6f} for {len(priced)} priced responses")
        if any("model" not in r for r in calls):
            raise SystemExit("One or more AI calls unavailable. Fallback measurements retained.")


if __name__ == "__main__":
    main()
