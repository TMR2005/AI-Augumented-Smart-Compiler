"""Run from the project root with python3 -B -m benchmarks.run."""
import argparse
import csv
import json
import os
import subprocess
import tempfile
from pathlib import Path
from llm.gemini import gemini_candidate, request_candidate

from llm.verifier import check_equivalence, interpret_tac, parse_tac

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "benchmarks"
EXPECTED = {"test": [15], "pressure_test": [205], "loops": [60, 30, 30],
            "loop_pressure": [1098]}
EXTRA = {
    "wide_sum": [138],
    "ordered_prints": list(range(16, 89, 8)),
    "branch_join": [190],
    "hot_loop": [855],
    "eight_live": [362],
    "carried_state": [99],
}
EXPECTED.update(EXTRA)


def run(*args, cwd=ROOT):
    env = os.environ.copy()
    if "--traditional" in args:
        env["MINIC_EXPORT_TAC"] = "1"
    process = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=60)
    if process.returncode or "Error at line" in process.stderr:
        raise RuntimeError(process.stdout + process.stderr)
    return process.stdout


def measure(work, name, mode, tac, compare=False):
    source = work / "input.tac"
    source.write_text(tac)
    asm = work / "program.s"
    args = [work / "backend", source, asm]
    if compare:
        args.append(work / "results/traditional.tac")
    stats, *decision = run(*args).splitlines()
    peak, slots, stores, loads = map(int, stats.split())
    static = sum(line.startswith("\t") for line in asm.read_text().splitlines())
    output = run("java", "-Djava.awt.headless=true", "-jar", ROOT / "examples/Mars4_5.jar",
                 "nc", "ic", "100000", asm, cwd=work)
    *printed, executed = map(int, output.split())
    if printed != EXPECTED[name] or interpret_tac(parse_tac(tac), {})[0] != printed:
        raise ValueError(f"{name} {mode} output mismatch: {output}")
    return dict(program=name, mode=mode, peak=peak, slots=slots, stores=stores,
                reloads=loads, static_mips=static, executed_mips=executed,
                output=" ".join(map(str, printed)), correctness="pass",
                gate=decision[0] if compare else "baseline")


def saved_provider(name, replay):
    record = HERE / "gemini-expanded" / (name + ".json")

    def provide(tac):
        if replay:
            data = json.loads(record.read_text())
            if data["baseline"] != tac:
                raise ValueError(f"Stale replay for {name}")
            if data.get("unavailable"):
                raise ConnectionError
            return data["candidate"]

        record.parent.mkdir(exist_ok=True)
        print(f"Requesting Gemini Flash-Lite Latest rewrite for {name}", flush=True)
        data = {"baseline": tac}
        try:
            data["candidate"] = gemini_candidate(tac)
        except (TimeoutError, ConnectionError):
            data["unavailable"] = True
            raise
        finally:
            if "candidate" in data or "unavailable" in data:
                record.write_text(json.dumps(data, indent=2) + "\n")
        return data["candidate"]

    return provide


def benchmark(work, server, gemini=False, traditional=False, replay=False):
    (work / "results").mkdir()
    run("make", f"BUILD_DIR={work}")
    run("cc", "-Isrc", "tests/backend.c", "src/codegen.c", "src/pressure_analyzer.c",
        "src/ir_gen.c", "src/tac_serializer.c", "-o", work / "backend")
    for name, expected in EXPECTED.items():
        if name in EXTRA and not (server or gemini or traditional or replay):
            continue
        directory = HERE / "cases" if name in EXTRA else ROOT / "examples"
        text = (directory / (name + ".mc")).read_text().replace("\u00a0", " ")
        # Make the backend's implicit zero initialization explicit for the verifier.
        if name == "loops":
            text = text.replace("int j;", "int j = 0;")
        source = work / (name + ".mc")
        source.write_text(text)
        run(work / "minic", source, "--traditional", cwd=work)
        raw = (work / "results/unoptimized_TAC.txt").read_text()
        baseline = (work / "results/traditional.tac").read_text()
        if interpret_tac(parse_tac(raw), {})[0] != expected:
            raise ValueError(f"{name} raw TAC disagrees with reference")
        reference = measure(work, name, "traditional", baseline)
        yield reference
        if traditional:
            continue
        if gemini or replay:
            providers = {"gemini-flash-lite-latest": saved_provider(name, replay)}
        elif server:
            providers = {"server": request_candidate}
        else:
            providers = {"codex": lambda _: (HERE / "codex" / (name + ".tac")).read_text()}
            if name == "loop_pressure":
                providers["saved"] = lambda _: (HERE / "saved_loop.tac").read_text()
        for mode, provider in providers.items():
            yield from evaluate(work, reference, baseline, mode, provider)


def evaluate(work, reference, baseline, mode, provider):
    name = reference["program"]
    row = dict(program=name, mode=mode, correctness="rejected", gate="verification")
    try:
        candidate = provider(baseline)
    except (TimeoutError, ConnectionError):
        candidate = None
        row.update(correctness="unavailable", gate="unavailable")
    if isinstance(candidate, str) and check_equivalence(baseline, candidate):
        try:
            row = measure(work, name, mode, candidate, compare=True)
        except (ValueError, RuntimeError, subprocess.TimeoutExpired):
            row.update(correctness="failed", gate="execution_failed")
        else:
            if candidate.strip() == baseline.strip():
                row["gate"] = "unchanged"
            elif row["gate"] == "accept" and row["executed_mips"] > reference["executed_mips"]:
                row["gate"] = "executed_mips"
    yield row
    accepted = row["gate"] == "accept"
    yield dict(row if accepted else reference, mode=mode + "-selected",
               gate="accepted" if accepted else "fallback_" + row["gate"])



def main():
    parser = argparse.ArgumentParser()
    provider = parser.add_mutually_exclusive_group()
    provider.add_argument("--gemini", action="store_true", help="Send baseline TAC to Gemini Flash-Lite Latest")
    provider.add_argument("--server", action="store_true", help="Call the local optimizer for each case")
    provider.add_argument("--traditional", action="store_true", help="Run all baselines without AI")
    provider.add_argument("--replay", action="store_true", help="Recheck saved expanded Gemini responses")
    args = parser.parse_args()
    if args.gemini:
        path = HERE / "gemini-expanded.csv"
    elif args.traditional:
        path = HERE / "traditional.csv"
    elif args.replay:
        path = HERE / "replay.csv"
    else:
        path = HERE / ("server-gated.csv" if args.server else "offline-gated.csv")
    rows = []
    with tempfile.TemporaryDirectory() as tmp, path.open("w", newline="") as out:
        for row in benchmark(Path(tmp), args.server, args.gemini, args.traditional, args.replay):
            if not rows:
                writer = csv.DictWriter(out, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            out.flush()
            rows.append(row)
    print(path.read_text())
    if any(row["correctness"] in ("unavailable", "failed") for row in rows):
        raise SystemExit("One or more requests or executions failed")


if __name__ == "__main__":
    main()
