import unittest

from benchmarks.holdout.report import interval
from benchmarks.holdout.study import PROGRAMS, TRIALS
from benchmarks.run import EXPECTED


class HoldoutTests(unittest.TestCase):
    def test_disjoint_programs(self):
        self.assertEqual(len(PROGRAMS), 12)
        self.assertEqual(TRIALS, 3)
        self.assertFalse({p.stem for p in PROGRAMS}.intersection(EXPECTED))
        self.assertEqual(len({p.read_text() for p in PROGRAMS}), len(PROGRAMS))

    def test_paired_interval(self):
        self.assertEqual(interval([3.0] * 12), (3.0, 3.0))
        low, high = interval([-10, 10] * 6)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)
