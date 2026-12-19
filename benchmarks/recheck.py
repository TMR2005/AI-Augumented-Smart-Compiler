"""Re-evaluate saved responses against today's compiler without changing the frozen study."""
import csv
import json
import tempfile
from pathlib import Path

from benchmarks.holdout.study import prepare, FIELDS
from benchmarks.overhead import HOLDOUT, measure_cli
from benchmarks.run import evaluate


def recheck(work, archive):
    refs = prepare(work)
    manifest = json.loads((archive / "manifest.json").read_text())
    if refs != manifest["references"]:
        raise ValueError("Traditional TAC or baseline changed. Collect new responses.")
    for name, data in refs.items():
        scheduler = measure_cli(work, name, "schedule")
        base = data["base"]
        tac = data["tac"]
        (work / "results/traditional.tac").write_text(tac)
        for repeat in range(1, manifest["repeats"] + 1):
            record = json.loads((archive / f"{repeat}-{name}.json").read_text())
            def provider(_):
                if record.get("unavailable"):
                    raise ConnectionError
                return record["candidate"]
            raw, _ = evaluate(work, base, tac, "ai", provider)
            if raw["correctness"] == "failed":
                raise ValueError(f"Execution failed for {name} trial {repeat}")
            # Both arms use static acceptance, even if MARS reports a slowdown.
            ai = raw if raw["gate"] in ("accept", "executed_mips") else base
            for arm, row in (("traditional", base), ("schedule", scheduler), ("ai", ai)):
                result = dict(program=name, repeat=repeat, arm=arm,
                              selected=scheduler["selected"] if arm == "schedule" else row["mode"],
                              ai_decision=raw["gate"] if arm == "ai" else "")
                result.update({k: row[k] for k in FIELDS})
                yield result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        rows = list(recheck(Path(tmp), HOLDOUT / "supplement/run"))
    with (HOLDOUT / "current-comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
