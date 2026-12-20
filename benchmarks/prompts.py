"""Compare prompt policies with the same hybrid pipeline and MARS oracle."""
import argparse
import csv
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from benchmarks.overhead import FIELDS, HOLDOUT, ROOT, measure_cli
from llm.gemini_prompt import STRATEGIES

OUT = Path(__file__).with_name("prompts.csv")
KEYS = ["trial", "strategy", "correct", *FIELDS]


def run_one(job):
    trial, name, budget, strategy = job
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / "minic").symlink_to(ROOT / "build/minic")
        row = measure_cli(work, name, "hybrid", budget, strategy)
        row.update(trial=trial, correct=True)
        if row.get("strategy") != strategy:
            raise RuntimeError("Rebuild MiniC with make -B")
        return row


def complete_groups(rows):
    groups = {}
    for r in rows:
        key = (r["program"], int(r["registers"]), int(r["trial"]), r["model"])
        if r["model"] and str(r["correct"]) == "True":
            groups.setdefault(key, {})[r["strategy"]] = r
    return [g for g in groups.values() if set(g) == set(STRATEGIES)]


def collect_batch(pool, jobs):
    """Pace batches to avoid exceeding 15 requests per minute."""
    for attempt in range(3):
        started = time.monotonic()
        pending = []
        for job, row in zip(jobs, pool.map(run_one, jobs)):
            if row.get("http_errors") == [429] and attempt < 2:
                pending.append(job)
                continue
            if not row.get("model"):
                raise SystemExit(f"Gemini unavailable: {row.get('reason')} {row.get('http_errors', '')}")
            yield row
        time.sleep(max(0, (65 if pending else 13) - (time.monotonic() - started)))
        if not pending:
            return
        jobs = pending


def collect(path, rounds, rows):
    done = {(int(r["trial"]), r["program"], int(r["registers"]), r["strategy"]) for r in rows}
    with ThreadPoolExecutor(max_workers=3) as pool, path.open("a", newline="") as stream:
        writer = csv.DictWriter(stream, KEYS, extrasaction="ignore", lineterminator="\n")
        if not stream.tell():
            writer.writeheader()
        for trial in range(1, rounds + 1):
            for program in sorted((HOLDOUT / "programs").glob("*.mc")):
                for budget in (4, 8, 12, 16):
                    jobs = [(trial, program.stem, budget, s) for s in STRATEGIES]
                    missing = [job for job in jobs if job not in done]
                    if not missing:
                        continue
                    for row in collect_batch(pool, missing):
                        writer.writerow(row)
                        stream.flush()
                        rows.append(row)
                        print(len(rows), program.stem, budget, row["strategy"], row["executed_mips"], flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Send holdout TAC to Gemini")
    parser.add_argument("--rounds", type=int, default=1)
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("Rounds must be positive")
    rows = []
    if args.out.exists():
        with args.out.open() as f:
            reader = csv.DictReader(f)
            if reader.fieldnames and reader.fieldnames != KEYS:
                parser.error("Choose a prompt benchmark CSV or a new output path")
            rows = list(reader)
    if args.live:
        collect(args.out, args.rounds, rows)
    groups = complete_groups(rows)
    print(len(groups), "complete matched triples")
    for s in STRATEGIES:
        print(s, {k: sum(int(g[s][k]) for g in groups) for k in
                  ("peak", "slots", "stores", "reloads", "static_mips", "executed_mips")})


if __name__ == "__main__":
    main()
