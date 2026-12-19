import unittest

from benchmarks.run import EXPECTED, EXTRA, HERE
from llm.gemini_prompt import optimization_request
from llm.verifier import check_equivalence


class BenchmarkTests(unittest.TestCase):
    def test_named_outputs(self):
        tac = "total = 1\nt12 = total + 1\nvalue = t12\ntotal = 2\nPRINT t12"
        prompt = optimization_request(tac)
        self.assertEqual(prompt.splitlines()[0], "Required named destinations: total, value")
        self.assertTrue(prompt.endswith(tac))
        self.assertFalse(check_equivalence(tac, "total = 2\nPRINT 2"))

    def test_cases_have_independent_references(self):
        self.assertEqual(set(EXTRA), {p.stem for p in (HERE / "cases").glob("*.mc")})
        self.assertEqual(EXPECTED["wide_sum"], [sum(5 + i for i in range(1, 13))])
        self.assertEqual(EXPECTED["hot_loop"],
                         [sum(n + i for n in range(10) for i in range(1, 10))])
        self.assertEqual(EXPECTED["branch_join"], [sum((7-i)*(7+i) for i in range(1, 6))])
        self.assertEqual(EXPECTED["carried_state"], [sum(range(1, 10)) + 9*sum(range(4))])
