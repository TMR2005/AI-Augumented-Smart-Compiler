"""Prepare, collect or replay the PolyBench-derived external evaluation."""
import argparse
import csv
import hashlib
import json
import random
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError

from benchmarks import run as bench
from benchmarks.ablation import BUDGETS, study
from benchmarks.external.adapt import HERE, OUTPUTS, reference
from llm.verifier import interpret_tac, parse_tac

REPEATS = 3


def prepare(work):
    bench.run("make", f"BUILD_DIR={work}")
    bench.run("cc", "-Isrc", "tests/backend.c", "src/codegen.c", "src/pressure_analyzer.c",
              "src/ir_gen.c", "src/tac_serializer.c", "-o", work / "backend")
    refs = {}
    for name in sorted(OUTPUTS):
        expected = reference(work, name)
        bench.EXPECTED[name] = expected
        src = HERE / "programs" / f"{name}.mc"
        (work / "case.mc").write_text(src.read_text())
        bench.run(work / "minic", "case.mc", "--traditional", cwd=work)
        raw = (work / "results/unoptimized_TAC.txt").read_text()
        tac = (work / "results/traditional.tac").read_text()
        if interpret_tac(parse_tac(raw), {})[0] != expected:
            raise ValueError(f"{name}: raw TAC differs from native reference")
        base = bench.measure(work, name, "traditional", tac)
        refs[name] = dict(base=base, tac=tac)
        print(name, base["peak"], base["executed_mips"], base["output"], flush=True)
    return refs


def freeze(folder, refs):
    paths = [HERE / "PLAN.md", HERE / "adapt.py", HERE / "study.py",
             *sorted((HERE / "upstream").glob("*")), *(HERE / "programs").glob("*.mc"),
             *(bench.ROOT / "src").glob("*.[chly]"), bench.ROOT / "Makefile",
             bench.ROOT / "examples/Mars4_5.jar", bench.ROOT / "tests/ablation_driver.c",
             bench.ROOT / "tests/backend.c", bench.HERE / "ablation.py", bench.HERE / "run.py",
             *(bench.ROOT / "llm" / f"{name}.py" for name in ("gemini", "gemini_prompt", "verifier"))]
    hashes = {str(path.relative_to(bench.ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
              for path in paths}
    manifest = dict(references=refs, hashes=hashes, repeats=REPEATS, budgets=list(BUDGETS))
    target = folder / "manifest.json"
    if target.exists():
        if json.loads(target.read_text()) != manifest:
            raise ValueError("Frozen study changed. Use a fresh directory with --out.")
    else:
        target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


def collect(folder, refs):
    def fetch(item):
        repeat, name = item
        path = folder / f"{repeat}-{name}.json"
        if path.exists():
            return
        record = {}
        start = time.monotonic()
        try:
            record["candidate"] = bench.gemini_candidate(refs[name]["tac"], metadata=record)
        except (TimeoutError, ConnectionError, URLError) as exc:
            record.update(unavailable=True, failure=type(exc).__name__)
        record["elapsed_s"] = round(time.monotonic()-start, 3)
        partial = path.with_suffix(".tmp")
        partial.write_text(json.dumps(record, indent=2) + "\n")
        partial.replace(path)
        print(path.name, record.get("finish", "unavailable"), flush=True)
        # Keep a modest request rate and avoid synchronized bursts.
        time.sleep(max(0, 7 - (time.monotonic()-start)))

    with ThreadPoolExecutor(max_workers=2) as pool:
        for repeat in range(1, REPEATS + 1):
            names = sorted(refs)
            random.Random(314159 + repeat).shuffle(names)
            list(pool.map(fetch, [(repeat, name) for name in names]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["baseline", "live", "replay"])
    parser.add_argument("--out", type=Path, default=HERE / "run")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        refs = prepare(work)
        freeze(args.out, refs)
        if args.mode == "baseline":
            return
        if args.mode == "live":
            collect(args.out, refs)
        rows = list(study(work, BUDGETS, archive=args.out, references=refs))
    filename = "replay.csv" if args.mode == "replay" else "measurements.csv"
    with (args.out / filename).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows), "paired rows")


if __name__ == "__main__":
    main()
