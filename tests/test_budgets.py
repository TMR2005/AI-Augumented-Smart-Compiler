import json
import os
import sys
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from benchmarks.ablation import selections, simulate
from llm.gemini import gemini_candidate
from llm.gemini_prompt import SYSTEM_PROMPT, system_prompt


class RegisterBudgets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.tmp.name)
        cls.compiler = cls.work / "minic"
        subprocess.run(["make", f"BUILD_DIR={cls.work}"], check=True, capture_output=True)
        cls.backend = cls.work / "backend"
        subprocess.run(["cc", "-Isrc", "tests/ablation_driver.c", "src/ir_gen.c",
                        "src/tac_serializer.c", "src/codegen.c", "src/pressure_analyzer.c",
                        "src/scheduler.c", "-o", cls.backend], check=True)
        (cls.work / "input.mc").write_text(Path("benchmarks/cases/wide_sum.mc").read_text())

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def invoke(self, *args):
        return subprocess.run([self.compiler, "input.mc", *args], cwd=self.work, capture_output=True,
                              text=True, timeout=10)

    def test_invalid_options(self):
        for args in [(), ("0",), ("17",), ("4.5",), ("-1",), ("8foo",), ("4", "--registers", "5")]:
            with self.subTest(args=args):
                self.assertNotEqual(self.invoke("--traditional", "--registers", *args).returncode, 0)

    def test_default_and_threshold(self):
        self.assertEqual(self.invoke("--traditional").returncode, 0)
        default = (self.work / "input.s").read_bytes()
        result = self.invoke("--registers", "8", "--traditional")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(default, (self.work / "input.s").read_bytes())
        self.assertIn("registers=8", result.stdout)
        result = self.invoke("--auto", "--registers", "12")
        self.assertIn("ai_gate=skipped", result.stdout)
        self.assertNotIn("AI_METRICS", result.stdout)
        self.assertEqual(simulate(self.work / "input.s")[0], "138")

    def test_live_clique(self):
        # Each of 18 simultaneously live names has exactly one definition and use.
        tac = self.work / "clique.tac"
        tac.write_text("\n".join([f"v{i} = {i}" for i in range(18)] +
                                 [f"PRINT v{i}" for i in range(18)]))
        for n in (1, 4, 8, 12, 16):
            with self.subTest(budget=n):
                lines = subprocess.check_output([self.backend, str(n), tac],
                                                cwd=self.work, text=True).splitlines()
                self.assertEqual(lines[0].split()[1:], ["18"] + [str(18-n)] * 3)
                asm = self.work / "traditional.s"
                self.assertEqual("$s7" in asm.read_text(), n == 16)
                self.assertEqual(simulate(asm)[0], " ".join(map(str, range(18))))

    def test_hybrid_cli_with_archived_candidate(self):
        # Exercise the real compiler/worker boundary with only HTTP generation mocked.
        record = Path("benchmarks/holdout/supplement/run/1-polynomial.json")
        candidate = json.loads(record.read_text())["candidate"]
        worker = self.work / "python3"
        worker.write_text(f"""#!{sys.executable}
import runpy, sys
from unittest.mock import patch
sys.argv = sys.argv[2:]  # remove the executable and -B
sys.path.insert(0, {str(Path.cwd())!r})
with patch('llm.gemini.gemini_candidate', return_value={candidate!r}):
    runpy.run_path(sys.argv[0], run_name='__main__')
""")
        worker.chmod(0o700)
        (self.work / "poly.mc").write_text(Path("benchmarks/holdout/programs/polynomial.mc").read_text())
        env = dict(os.environ, PATH=str(self.work))
        result = subprocess.run([self.compiler, "poly.mc", "--hybrid", "--registers", "8"],
                                cwd=self.work, env=env, capture_output=True, text=True, check=True)
        self.assertIn("selected=hybrid", result.stdout)
        self.assertEqual(simulate(self.work / "poly.s"), ("0 -410 -35430 -740172", 135))

    def test_scratch_registers(self):
        result = self.invoke("--schedule", "--registers", "1")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(simulate(self.work / "input.s")[0], "138")


class AblationPolicy(unittest.TestCase):
    def test_guarded_choices(self):
        self.assertEqual(selections({"schedule": "accept"})["hybrid"], "scheduler")
        gates = dict(schedule="accept", ai="accept", compare="slots", hybrid="accept")
        self.assertEqual(selections(gates), dict(traditional="traditional", schedule="scheduler",
                         verified_only="gemini", ai="gemini", compare="scheduler", hybrid="combined"))
        gates.update(schedule="tie", ai="stores", compare="stores", hybrid="tie")
        self.assertEqual(selections(gates)["verified_only"], "gemini")
        self.assertEqual(selections(gates)["hybrid"], "traditional")

    def test_model_budget(self):
        self.assertEqual(system_prompt(8), SYSTEM_PROMPT)
        with patch("llm.gemini_config.get_api_key", return_value="test"), patch("llm.gemini.urlopen") as http:
            http.return_value.__enter__.return_value.read.return_value = b'{"candidates":[]}'
            self.assertIsNone(gemini_candidate("PRINT 1", registers=4))
            payload = json.loads(http.call_args.args[0].data)
            self.assertIn("4 allocatable registers", payload["systemInstruction"]["parts"][0]["text"])
