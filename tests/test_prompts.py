import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.prompts import complete_groups
from dashboard.server import app, ROOT
from llm.gemini_prompt import build_prompt, STRATEGIES, SYSTEM_PROMPT
from llm.gemini import gemini_candidate


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.source = (ROOT / "benchmarks/cases/hot_loop.mc").read_text()

    def preview(self, strategy, budget=4):
        return self.client.post("/api/preview", json=dict(
            mode="hybrid", strategy=strategy, budget=budget, source=self.source))

    def test_fixed_and_budget_aware(self):
        self.assertEqual(self.preview("fixed").json["system"], SYSTEM_PROMPT)
        self.assertEqual(build_prompt("PRINT 0", 8, "fixed"), build_prompt("PRINT 0", 8))
        self.assertIn("4 allocatable registers", self.preview("budget-aware").json["system"])
        self.assertEqual(self.preview("unknown").status_code, 400)
        with self.assertRaises(ValueError):
            build_prompt("PRINT 0", 4, "adaptive")

    def test_adaptive_priority_and_feedback(self):
        for budget, phrase in [(4, "reducing spill"), (8, "Balance"), (12, "fewer emitted"),
                               (16, "Reuse available")]:
            result = self.preview("adaptive", budget).json
            self.assertIn(phrase, result["system"])
            self.assertIn("peak=11", result["system"])
            self.assertIn("slots=" + str(result["feedback"]["slots"]), result["system"])
            self.assertNotIn("GEMINI_API_KEY", result["system"])

    def test_preview_matches_http_request(self):
        preview = self.preview("adaptive").json
        tac = preview["message"].split("Optimize the following TAC:\n", 1)[1]
        with patch("llm.gemini_config.get_api_key", return_value="test"), patch("llm.gemini.urlopen") as http:
            http.return_value.__enter__.return_value.read.return_value = b'{}'
            gemini_candidate(tac, registers=4, strategy="adaptive", feedback=preview["feedback"])
            request = json.loads(http.call_args.args[0].data)
        self.assertEqual(request["systemInstruction"]["parts"][0]["text"], preview["system"])
        self.assertEqual(request["contents"][0]["parts"][0]["text"], preview["message"])

    def test_real_cli_worker_receives_measured_costs(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "case.mc").write_text(self.source)
            worker = work / "python3"
            worker.write_text(f"""#!{sys.executable}
import runpy, sys
from unittest.mock import patch
sys.argv=sys.argv[2:]
sys.path.insert(0, {str(ROOT)!r})
def mock(tac, **kwargs):
    import json
    print("MOCK", json.dumps(kwargs))
    return "PRINT 99999"
with patch('llm.gemini.gemini_candidate', side_effect=mock):
    runpy.run_path(sys.argv[0], run_name='__main__')
""")
            worker.chmod(0o700)
            cmd = [ROOT / "build/minic", "case.mc", "--hybrid", "--registers", "4", "--prompt"]
            env = dict(os.environ, PATH=folder)
            output = subprocess.check_output([*cmd, "adaptive"], cwd=work, env=env, text=True)
            sent = json.loads(next(l[5:] for l in output.splitlines() if l.startswith("MOCK ")))
            self.assertEqual(sent["feedback"], self.preview("adaptive").json["feedback"])
            self.assertEqual(sent["strategy"], "adaptive")
            self.assertIn("ai_gate=unverified", output)
            self.assertNotEqual(subprocess.run([*cmd, "bad"], cwd=work, env=env, capture_output=True).returncode, 0)

    def test_only_complete_matching_runs_compared(self):
        rows = [dict(program="p", registers="4", trial="1", strategy=s, correct=True, model="same")
                for s in STRATEGIES]
        self.assertEqual(len(complete_groups(rows)), 1)
        resumed = [rows[0], rows[1], dict(rows[2], registers=4, trial=1)]
        self.assertEqual(len(complete_groups(resumed)), 1)
        for key, other in [("registers", "8"), ("correct", False), ("model", "other"), ("trial", "2")]:
            self.assertEqual(complete_groups([*rows[:2], dict(rows[2], **{key: other})]), [])

    def test_rate_limit_only_retries_unfinished_calls(self):
        from benchmarks.prompts import collect_batch
        from unittest.mock import Mock
        pool = Mock()
        first, second = dict(model="test", strategy="fixed"), dict(model="test", strategy="adaptive")
        pool.map.side_effect = [[first, {"http_errors": [429]}], [second]]
        with patch("benchmarks.prompts.time.sleep"):
            self.assertEqual(list(collect_batch(pool, ["first", "second"])), [first, second])
        self.assertEqual(pool.map.call_args.args[1], ["second"])

    def test_report_compares_matched_trials(self):
        from benchmarks.prompt_report import report
        rows = [dict(program="demo", registers="8", trial="1", strategy=s, correct=True,
                     model="example", peak="1", slots="0", stores="0", reloads="0",
                     verified=True, selected="ai", static_mips="10", executed_mips=str(n))
                for s, n in zip(STRATEGIES, (100, 80, 90))]
        summary = report(rows + [dict(rows[0], registers="4")])
        self.assertIn("Excluded 1 unmatched", summary)
        self.assertIn("| 8 | 1 | 100 | 80 | 90 | +10.00% | -12.50% |", summary)
