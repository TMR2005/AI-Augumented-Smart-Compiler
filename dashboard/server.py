"""Loopback-only compiler UI. All live artifacts are private to one request."""
import csv
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from flask import Flask, request, abort
from llm.gemini_prompt import STRATEGIES, COST_KEYS, build_prompt
from benchmarks.prompts import OUT, complete_groups

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks"
app = Flask(__name__, static_folder="dist", static_url_path="")
app.config["MAX_CONTENT_LENGTH"] = 64000


@app.before_request
def local_only():
    if request.host.split(":")[0] not in {"localhost", "127.0.0.1"}:
        abort(403)
    if request.method == "POST" and request.headers.get("Origin", request.host_url.rstrip("/")) != request.host_url.rstrip("/"):
        abort(403)


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/data")
def data():
    studies = {}
    for suite, file in [("PolyBench/C", "external/run/measurements.csv"), ("MiniC holdout", "ablation.csv")]:
        with (BENCH / file).open() as stream:
            studies[suite] = list(csv.DictReader(stream))
    sources = {p.stem: p.read_text() for folder in ["cases", "external/programs", "holdout/programs"]
               for p in sorted((BENCH / folder).glob("*.mc"))}
    return dict(studies=studies, sources=sources)


@app.get("/api/prompts")
def prompt_results():
    rows = []
    if OUT.exists():
        with OUT.open() as stream:
            rows = list(csv.DictReader(stream))
    groups = complete_groups(rows)
    return dict(rows=[g[s] for g in groups for s in STRATEGIES], recorded=len(rows))


def trace(stdout, folder):
    result = dict(costs=[], flow=[], variables=[])
    result["ast"] = stdout.split("BEGIN_AST\n")[1].split("END_AST")[0].splitlines()
    for line in stdout.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "RESULT":
            result.update(item.split("=", 1) for item in parts[1:])
        elif parts[0] == "COST":
            result["costs"].append(dict((s.split("=", 1) for s in parts[2:]), variant=parts[1]))
        elif parts[0] == "VAR":
            result["variables"].append([parts[1], *map(int, parts[2:])])
        elif parts[0] == "FLOW":
            result["flow"].append(list(map(int, parts[1:])))
        elif parts[0] == "AI_METRICS":
            metrics = json.loads(line.partition(" ")[2])
            result["strategy"] = metrics.get("strategy")
            result["verified"] = metrics.get("verified", False)
            result["verification"] = metrics.get("reason", "No verified rewrite returned")
    for key, file in dict(raw="results/unoptimized_TAC.txt", baseline="results/traditional.tac",
                          tac="results/selected.tac", assembly="input.s").items():
        result[key] = (folder / file).read_text()
    return result


def execute(folder):
    try:
        run = subprocess.run(["java", "-Djava.awt.headless=true", "-jar", ROOT / "examples/Mars4_5.jar",
                              "nc", "ic", "100000", "input.s"], cwd=folder, capture_output=True,
                             text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return dict(runtimeError="MARS unavailable or exceeded 8 seconds")
    output, _, count = run.stdout.strip().rpartition("\n")
    if run.returncode or not count.isdigit() or re.search("error|maximum|terminated", output, re.I):
        return dict(runtimeError=(run.stdout or run.stderr)[:600] or "Execution failed")
    return dict(output=output.strip(), executed=int(count))


@app.post("/api/preview")
@app.post("/api/compile")
def compile_program():
    body = request.get_json()
    if not isinstance(body, dict):
        abort(400)
    mode, budget, source = (body.get(k) for k in ("mode", "budget", "source"))
    if mode not in ("traditional", "schedule", "ai", "compare", "hybrid") or type(budget) != int or not 1 <= budget <= 16:
        return {"error": "Invalid optimization or budget"}, 400
    preview = request.path == "/api/preview"
    strategy = body.get("strategy", "budget-aware")
    if strategy not in STRATEGIES:
        return {"error": "Invalid prompt strategy"}, 400
    if preview:
        mode = "traditional"
    online = mode not in ("traditional", "schedule")
    if online and body.get("allowGemini") is not True:
        return {"error": "Gemini requires explicit consent"}, 400
    if not isinstance(source, str) or not source.strip() or len(source) > 16000 or "\0" in source or re.search(r"\w{64}", source):
        return {"error": "Enter MiniC source up to 16,000 characters with identifiers under 64 characters."}, 400
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "input.mc").write_text(source)
        try:
            command = [ROOT / "build/minic", "input.mc", "--" + mode, "--registers", str(budget)]
            if online:
                command.extend(["--prompt", strategy])
            proc = subprocess.run(command,
                                  cwd=folder, capture_output=True, text=True, timeout=90,
                                  env=dict(os.environ, MINIC_DASHBOARD="1"))
        except subprocess.TimeoutExpired:
            return {"error": "Compilation timed out"}, 408
        except OSError:
            return {"error": "Run make to build MiniC first"}, 503
        if proc.returncode:
            return {"error": (proc.stderr or proc.stdout or "Compilation failed")[:1200]}, 422
        result = trace(proc.stdout, folder)
        if preview:
            feedback = {k: int(result["costs"][0][k]) for k in COST_KEYS}
            system, message = build_prompt(result["baseline"], budget, strategy, feedback)
            return dict(system=system, message=message, feedback=feedback)
        return {**result, **execute(folder)}


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5177)
