"""Paired register-budget ablations on frozen Gemini rewrites. No network access."""
import argparse
import csv
import json
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from benchmarks.holdout.study import prepare
from benchmarks.run import ROOT, HERE, run
from llm.verifier import verify

ARCHIVE = HERE / "holdout/supplement/run"
BUDGETS = (4, 8, 12, 16)
ARMS = ("traditional", "schedule", "verified_only", "ai", "compare", "hybrid")
COSTS = ("peak", "slots", "stores", "reloads")


def selections(gates):
    local = "scheduler" if gates["schedule"] == "accept" else "traditional"
    raw = "gemini" if "ai" in gates else "traditional"
    ai = raw if gates.get("ai") == "accept" else "traditional"
    compare = raw if gates.get("compare") == "accept" else local
    hybrid = "combined" if gates.get("hybrid") == "accept" else compare
    return dict(zip(ARMS, ("traditional", local, raw, ai, compare, hybrid)))


def simulate(asm):
    output = run("java", "-Djava.awt.headless=true", "-jar", ROOT / "examples/Mars4_5.jar",
                 "nc", "ic", "100000", asm, cwd=asm.parent)
    *printed, executed = map(int, output.split())
    return " ".join(map(str, printed)), executed


def study(work, budgets, *, archive=ARCHIVE, references=None):
    refs = prepare(work) if references is None else references
    manifest = json.loads((archive / "manifest.json").read_text())
    if refs != manifest["references"]:
        raise ValueError("Traditional baseline changed. Cannot pair recorded rewrites.")
    driver = work / "ablation"
    run("cc", "-Isrc", "tests/ablation_driver.c", "src/codegen.c", "src/pressure_analyzer.c",
        "src/scheduler.c", "src/ir_gen.c", "src/tac_serializer.c", "-o", driver)
    tasks, trials = {}, []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, ref in refs.items():
            base = work / "base.tac"
            base.write_text(ref["tac"])
            for repeat in range(1, manifest["repeats"] + 1):
                record = json.loads((archive / f"{repeat}-{name}.json").read_text())
                candidate = record.get("candidate")
                if record.get("unavailable"):
                    verified, reason = False, "unavailable"
                elif not candidate:
                    verified, reason = False, "incomplete"
                else:
                    verified, reason = verify(ref["tac"], candidate)
                proposal = work / "proposal.tac"
                if verified:
                    proposal.write_text(candidate + "\n")
                for budget in budgets:
                    args = [driver, str(budget), base]
                    if verified:
                        args.append(proposal)
                    gates, variants = {}, {}
                    for line in run(*args, cwd=work).splitlines():
                        label, *values = line.split()
                        if label == "gate":
                            gates[values[0]] = values[1]
                            continue
                        asm = (work / f"{label}.s").read_text()
                        if asm not in tasks:
                            path = work / f"sim{len(tasks)}.s"
                            path.write_text(asm)
                            tasks[asm] = pool.submit(simulate, path)
                        stats = dict(zip(COSTS, map(int, values)))
                        stats["static_mips"] = sum(s.startswith("\t") for s in asm.splitlines())
                        variants[label] = stats, tasks[asm]
                    trials.append((name, repeat, budget, verified, reason, gates, variants))
        print(f"Checking {len(tasks)} distinct MIPS programs", flush=True)
        for name, repeat, budget, verified, reason, gates, variants in trials:
            for label, (stats, task) in variants.items():
                output, executed = task.result()
                if output != refs[name]["base"]["output"]:
                    raise ValueError(f"Wrong output for {name} trial {repeat} at {budget}: {label}")
                stats.update(output=output, executed_mips=executed)
            for arm, selected in selections(gates).items():
                decision = {"traditional": "baseline", "verified_only": "verified"}.get(arm)
                if decision is None:
                    decision = gates.get(arm, "verification_failed")
                if not verified and arm == "verified_only":
                    decision = "verification_failed"
                yield dict(program=name, repeat=repeat, registers=budget, arm=arm,
                           selected=selected, gate=decision, verified=verified, verification=reason,
                           **variants[selected][0])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registers", type=int, nargs="+", default=BUDGETS)
    parser.add_argument("--out", type=Path, default=HERE / "ablation.csv")
    args = parser.parse_args()
    if len(set(args.registers)) != len(args.registers) or any(n not in range(1, 17) for n in args.registers):
        parser.error("Use distinct budgets from 1 to 16")
    with tempfile.TemporaryDirectory() as tmp:
        rows = list(study(Path(tmp), args.registers))
    with args.out.open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} measurements to {args.out}")


if __name__ == "__main__":
    main()
