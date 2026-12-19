import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from llm.compiler_bridge import propose
from llm.gemini import usage_metrics
from llm.verifier import verify


class Verification(unittest.TestCase):
    def test_counterexample_outside_samples(self):
        passed, reason = verify("t0 = x\nPRINT 0", "t1 = x = 424242\nPRINT t1")
        self.assertFalse(passed)
        self.assertIn("Z3", reason)

    def test_wrapping(self):
        passed, reason = verify("t1 = x + 1\nt2 = t1 - 1\nPRINT t2", "PRINT x")
        self.assertTrue(passed)
        self.assertIn("Z3", reason)

    def test_cfg_join(self):
        # The bad path never runs on this input, but must be defined at the join.
        ok, detail = verify("PRINT 1", "IFZ 1 GOTO L\nt0 = 1\nL:\nPRINT t0")
        self.assertFalse(ok)
        self.assertIn("undefined", detail)

    def test_math_faults(self):
        for expr in ["-2147483648 / -1", "3 / 0", "5 % 0", "2147483648"]:
            self.assertFalse(verify("PRINT 0", f"t1 = {expr}\nPRINT 0")[0])

    def test_billing(self):
        result = usage_metrics("gemini-3.5-flash-lite", dict(
            promptTokenCount=1000, cachedContentTokenCount=100,
            candidatesTokenCount=50, thoughtsTokenCount=10))
        self.assertAlmostEqual(result["estimated_usd"], 0.000423)
        self.assertIsNone(usage_metrics("unknown", {})["estimated_usd"])

    def test_fail_closed_worker(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"in", Path(tmp)/"out"
            src.write_text("PRINT 1")
            for value in [RuntimeError("missing GEMINI_API_KEY"), "PRINT 2", "PRINT 1"]:
                log = io.StringIO()
                with patch("llm.compiler_bridge.gemini_candidate", side_effect=[value]), redirect_stdout(log):
                    ok = propose(src, dst, "gemini")
                metric = json.loads(log.getvalue().split(" ", 1)[1])
                self.assertIn("request_ms", metric)
                self.assertEqual(ok, value == "PRINT 1")
                self.assertEqual(dst.exists(), ok)


class CLITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.tmp.name)
        subprocess.run(["make", f"BUILD_DIR={cls.folder}"], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def compile(self, text, mode):
        src = self.folder / "sample.mc"
        src.write_text(text)
        return subprocess.run([self.folder/"minic", src, mode], cwd=self.folder, check=True,
                              timeout=10, capture_output=True, text=True).stdout

    def test_auto_skips_low_pressure(self):
        output = self.compile("print(42);", "--auto")
        self.assertIn("ai_gate=skipped", output)
        self.assertNotIn("AI_METRICS", output)

    def test_division_by_zero_does_not_hang(self):
        self.compile("print(1 / 0);", "--traditional")
        self.assertIn("div ", (self.folder / "sample.s").read_text())

    def test_scheduler(self):
        output = self.compile(Path("benchmarks/cases/hot_loop.mc").read_text(), "--schedule")
        self.assertIn("selected=scheduler", output)
        self.assertIn("slots=0", output)
        actual = subprocess.check_output(["java", "-Djava.awt.headless=true", "-jar",
                                          "examples/Mars4_5.jar", "nc", "10000",
                                          self.folder / "sample.s"], timeout=15, text=True)
        self.assertEqual(actual.strip(), "855")

    def test_raw_schedules(self):
        exe = self.folder / "scheduler"
        subprocess.run(["cc", "-Isrc", "tests/scheduler_driver.c", "src/scheduler.c",
                        "src/ir_gen.c", "src/tac_serializer.c", "src/pressure_analyzer.c",
                        "-o", exe], check=True)
        src, dst = self.folder / "base", self.folder / "scheduled"
        for tac in [
            "x = 2\ny = x\nx = 4\nz = y + x\nPRINT z\nx = 5\nPRINT x",
            "x = 1\ny = 2\nPRINT y\nx = x + y\nPRINT x\nPRINT y",
            "x = 2\ny = 8\nz = y / x\ny = 1\nPRINT z",
            "x = 0\ny = 1\nL:\ny = y + x\nx = x + 1\nt0 = x < 4\nIFZ t0 GOTO E\nGOTO L\nE:\nPRINT y",
        ]:
            src.write_text(tac)
            subprocess.run([exe, src, dst], check=True)
            self.assertTrue(verify(tac, dst.read_text())[0])
