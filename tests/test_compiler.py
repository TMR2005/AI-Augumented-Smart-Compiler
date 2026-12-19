import subprocess
import tempfile
import unittest
from pathlib import Path

from llm.verifier import check_equivalence, interpret_tac, parse_tac


class VerifierTests(unittest.TestCase):
    def test_arithmetic(self):
        for expr, result in [("-7 / 3", -2), ("-7 % 3", -1), ("2 = 2", 1),
                             ("1 > 2", 0), ("2147483647 + 1", -2147483648)]:
            self.assertTrue(check_equivalence(f"t0 = {expr}\nPRINT t0", f"PRINT {result}"))

    def test_rejections(self):
        for bad in ["", "PRINT 1 garbage", "PRINT 1\nPRINT 1", "GOTO missing",
                    "L:\nL:\nPRINT 1", "L:\nGOTO L", "PRINT t0", "PRINT x",
                    "t0 = 1 / 0\nPRINT 1", "t0 = 5 & 1\nPRINT 1"]:
            self.assertFalse(check_equivalence("PRINT 1", bad), bad)
        self.assertFalse(check_equivalence("total = 0", "total = 1"))
        self.assertFalse(check_equivalence("PRINT x", "PRINT y"))
        self.assertFalse(check_equivalence("PRINT 1\nPRINT 2", "PRINT 2\nPRINT 1"))


class BackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        subprocess.run(["cc", "-Isrc", "tests/backend.c", "src/codegen.c",
                        "src/pressure_analyzer.c", "src/ir_gen.c", "src/tac_serializer.c",
                        "-o", cls.root / "backend"], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def execute(self, source, expected):
        tac, asm = self.root / "program.txt", self.root / "program.s"
        tac.write_text(source)
        self.assertEqual(interpret_tac(parse_tac(source), {})[0], expected)
        stats = subprocess.check_output([self.root / "backend", tac, asm], text=True)
        actual = subprocess.check_output(["java", "-Djava.awt.headless=true", "-jar",
                                          "examples/Mars4_5.jar", "nc", "10000", asm],
                                         text=True, timeout=15)
        self.assertEqual(actual.split(), list(map(str, expected)))
        peak, slots, stores, loads = map(int, stats.split())
        code = asm.read_text()
        self.assertEqual((slots, stores, loads),
                         (code.count(".word"), code.count("\tsw "), code.count("\tlw ")))
        return peak, slots, stores, loads

    def test_back_edge(self):
        # The value of x must survive the write to dead across the back edge.
        source = """x = 0
L:
x = x + 1
PRINT x
t100 = x < 3
IFZ t100 GOTO done
dead = 22
GOTO L
done:
PRINT 4"""
        self.assertEqual(self.execute(source, [1, 2, 3, 4]), (2, 0, 0, 0))

    def test_spills(self):
        for count in (8, 12):
            lines = [f"v{i} = {i}" for i in range(count)]
            lines += [f"PRINT v{i}" for i in range(count)]
            spills = count - 8
            self.assertEqual(self.execute("\n".join(lines), list(range(count))),
                             (count, spills, spills, spills))

    def test_jump_and_join(self):
        source = """total = 7
IFZ total GOTO other
total = total * 3
GOTO end
other:
total = 0
end:
PRINT total"""
        self.assertEqual(self.execute(source, [21]), (1, 0, 0, 0))

    def test_static_gate(self):
        base = self.root / "base.tac"
        candidate = self.root / "rewrite.tac"
        base.write_text("t1 = 0\nx = 1\ny = 2\nPRINT 1\nPRINT 2\n")
        for text, reason in [
            (base.read_text(), "tie"),
            ("x = 1\ny = 2\nPRINT x\nPRINT y\n", "peak"),
            ("t1 = 0\nx = 1\ny = 2\nt0 = 0\nPRINT 1\nPRINT 2\n", "static_mips"),
            ("x = 1\ny = 2\nPRINT 1\nPRINT 2\n", "accept"),
        ]:
            candidate.write_text(text)
            result = subprocess.check_output([self.root / "backend", candidate,
                                               self.root / "rewrite.s", base], text=True)
            self.assertEqual(result.splitlines()[-1], reason)


class SelectionTests(unittest.TestCase):
    def test_selection(self):
        from benchmarks.run import evaluate
        from unittest.mock import patch

        base = dict(program="test", executed_mips=17, correctness="pass", gate="baseline")
        for tac, cost, decision, expected in [
            ("PRINT 0", 10, "accept", "fallback_verification"),
            ("PRINT 15", 18, "accept", "fallback_executed_mips"),
            ("PRINT 15", 12, "stores", "fallback_stores"),
            ("PRINT 15", 12, "accept", "accepted"),
        ]:
            with patch("benchmarks.run.measure", return_value=dict(base, gate=decision,
                                                                    executed_mips=cost)) as measure:
                _, selected = evaluate(None, base, "t0 = 15\nPRINT t0", "model", lambda _: tac)
                self.assertEqual(selected["gate"], expected)
                self.assertEqual(selected["executed_mips"], cost if expected == "accepted" else 17)
                if expected == "fallback_verification":
                    measure.assert_not_called()
