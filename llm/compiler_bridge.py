"""One-shot compiler worker. The C caller owns the private exchange directory."""
import json
import os
import sys
import time
from pathlib import Path

if __package__ is None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from llm.gemini import gemini_candidate, request_candidate
from llm.verifier import verify


def propose(source, destination, provider, registers=8):
    tac = source.read_text()
    strategy = os.getenv("MINIC_PROMPT", "budget-aware")
    feedback = json.loads(os.getenv("MINIC_FEEDBACK", "null"))
    metrics = dict(strategy=strategy, provider=provider, verified=False, registers=registers)
    start = time.perf_counter()
    try:
        try:
            if provider == "server":
                candidate = request_candidate(tac, registers)
            else:
                candidate = gemini_candidate(tac, retries=0, metadata=metrics, registers=registers,
                                             strategy=strategy, feedback=feedback)
        finally:
            metrics["request_ms"] = round(1000 * (time.perf_counter() - start), 3)
        if not candidate:
            metrics["reason"] = "no complete candidate"
            return False
        start = time.perf_counter()
        passed, reason = verify(tac, candidate)
        metrics.update(verification_ms=round(1000 * (time.perf_counter() - start), 3),
                       verified=passed, reason=reason)
        if passed:
            destination.write_text(candidate + "\n")
        return passed
    except RuntimeError as exc:
        metrics["reason"] = str(exc)
    except (OSError, ValueError, KeyError) as exc:
        metrics["reason"] = type(exc).__name__
    finally:
        print("AI_METRICS " + json.dumps(metrics, sort_keys=True), flush=True)
    return False


if __name__ == "__main__":
    sys.exit(0 if propose(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int(sys.argv[4])) else 1)
