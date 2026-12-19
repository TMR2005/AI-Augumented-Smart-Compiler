"""Frozen repeated evaluation. Run from the repository root."""
import argparse
import csv
import hashlib
import json
import random
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import URLError

from benchmarks import run as bench

HERE = Path(__file__).resolve().parent
TRIALS = 3
PROGRAMS = sorted((HERE / "programs").glob("*.mc"))
FIELDS = ("peak", "slots", "stores", "reloads", "static_mips", "executed_mips")


def prepare(work):
    (work / "results").mkdir()
    bench.run("make", f"BUILD_DIR={work}")
    bench.run("cc", "-Isrc", "tests/backend.c", "src/codegen.c", "src/pressure_analyzer.c",
              "src/ir_gen.c", "src/tac_serializer.c", "-o", work / "backend")
    refs = {}
    for source in PROGRAMS:
        name = source.stem
        body = source.read_text()
        (work / "oracle.c").write_text(
            '#include <stdio.h>\nvoid print(int x){printf("%d\\n",x);}\nint main(void){\n'
            + body + '\nreturn 0;\n}\n')
        bench.run("cc", "-std=c11", "-O0", "oracle.c", "-o", "oracle", cwd=work)
        expected = list(map(int, bench.run(work / "oracle", cwd=work).split()))
        bench.EXPECTED[name] = expected
        (work / "case.mc").write_text(body)
        bench.run(work / "minic", "case.mc", "--traditional", cwd=work)
        tac = (work / "results/traditional.tac").read_text()
        base = bench.measure(work, name, "traditional", tac)
        refs[name] = {"tac": tac, "base": base}
        print(name, base["peak"], base["executed_mips"], base["output"], flush=True)
    return refs


def freeze(refs, folder):
    paths = [bench.ROOT / "llm/gemini.py", bench.ROOT / "llm/compiler_bridge.py", *PROGRAMS, bench.ROOT / "llm/gemini_prompt.py", bench.ROOT / "llm/verifier.py",
             bench.ROOT / "benchmarks/run.py", HERE / "PLAN.md", HERE / "study.py",
             bench.ROOT / "tests/backend.c", bench.ROOT / "examples/Mars4_5.jar",
             *(bench.ROOT / "src").glob("*.[chly]")]
    hashes = {str(p.relative_to(bench.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in paths}
    manifest = json.dumps(dict(hashes=hashes, references=refs, repeats=TRIALS), sort_keys=True, indent=2)
    target = folder / "manifest.json"
    if target.exists() and target.read_text() != manifest:
        raise ValueError("Frozen inputs changed. Use a new output directory.")
    target.write_text(manifest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["baseline", "live", "replay"])
    parser.add_argument("--out", type=Path, default=HERE / "run")
    args = parser.parse_args()
    folder = args.out
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        refs = prepare(work)
        freeze(refs, folder)
        if args.mode == "baseline":
            return
        trials = []
        for repeat in range(1, TRIALS + 1):
            names = sorted(refs)
            random.Random(314159 + repeat).shuffle(names)
            trials.extend((repeat, name) for name in names)

        def fetch(item):
            repeat, name = item
            path = folder / f"{repeat}-{name}.json"
            if not path.exists():
                if args.mode == "replay":
                    raise ValueError(f"Missing response {path}")
                data = {}
                try:
                    data["candidate"] = bench.gemini_candidate(refs[name]["tac"], metadata=data)
                except (TimeoutError, ConnectionError, URLError):
                    data["unavailable"] = True
                path.write_text(json.dumps(data, indent=2) + "\n")
                print("Saved", path.name, flush=True)
            return json.loads(path.read_text())

        rows = []
        with ThreadPoolExecutor(max_workers=3) as pool:
            for (repeat, name), data in zip(trials, pool.map(fetch, trials)):
                base, tac = refs[name]["base"], refs[name]["tac"]
                (work / "results/traditional.tac").write_text(tac)

                def provider(_):
                    if data.get("unavailable"):
                        raise ConnectionError
                    return data["candidate"]

                raw, gated = bench.evaluate(work, base, tac, "gemini", provider)
                eligible = base["peak"] > 8
                use = eligible and raw["gate"] in ("accept", "executed_mips")
                normal = raw if use else base
                for variant, row in [("traditional", base), ("candidate", raw),
                                     ("normal", normal), ("benchmark", gated)]:
                    result = dict(program=name, repeat=repeat, variant=variant,
                                  decision=row["gate"], correctness=row["correctness"], output=row.get("output", ""))
                    if variant == "normal":
                        result["decision"] = ("accepted" if use else "fallback_" + raw["gate"]) if eligible else "skipped"
                    result.update({key: row.get(key, "") for key in FIELDS})
                    rows.append(result)
        if any(r["correctness"] == "failed" for r in rows):
            raise ValueError("Candidate execution failed. Investigate before reporting results.")
        filename = "replay.csv" if args.mode == "replay" else "measurements.csv"
        with (folder / filename).open("w", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
