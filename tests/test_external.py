import json
import re
import unittest

from benchmarks.external.adapt import HERE, OUTPUTS, adapt
from benchmarks.external.report import sign_test
from benchmarks.holdout.report import interval


class ExternalSuiteTests(unittest.TestCase):
    def test_complete_source_groups(self):
        self.assertEqual(len(OUTPUTS), 13)
        self.assertEqual(set(OUTPUTS), {p.stem for p in (HERE / "upstream").glob("*.c")})
        for name, outputs in OUTPUTS.items():
            source = (HERE / "upstream" / f"{name}.c").read_text()
            self.assertEqual(re.findall(r'POLYBENCH_DUMP_BEGIN\("(\w+)"\)', source), outputs.split())
            mini, _ = adapt(name)
            self.assertEqual(mini, (HERE / "programs" / f"{name}.mc").read_text())

    def test_reference_shapes(self):
        refs = json.loads((HERE / "run/manifest.json").read_text())["references"]
        self.assertEqual(set(refs), set(OUTPUTS))
        for name, ref in refs.items():
            self.assertEqual(len(ref["base"]["output"].split()),
                             (HERE / "programs" / f"{name}.mc").read_text().count("print("))

    def test_sign_test(self):
        self.assertIsNone(sign_test([0, 0]))
        self.assertEqual(sign_test([1, 1, -1, -1]), 1)
        self.assertEqual(sign_test([0, 1, 2, 3, 4]), 0.125)
        self.assertEqual(sign_test([-1, -2, -3, -4]), 0.125)
        self.assertEqual(interval([4] * 13), (4, 4))
