"""benchgate tests (ADR-0146)."""
import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import benchgate  # noqa: E402


def _clock(times):
    return lambda: next(times)


def _work(n):
    def fn():
        return sum(range(n))
    return fn


class TestBudgets(unittest.TestCase):
    def test_closed_four_eyes(self):
        for b in benchgate.BUDGETS:
            self.assertGreaterEqual(
                len(benchgate.get_budget(b)["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(benchgate.BenchError) as ctx:
            benchgate.get_budget("vibe")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"vibe": {"ceiling_ms": 1, "samples": 1,
                          "ratified_by": ("one",)}}
        with self.assertRaises(benchgate.BenchError):
            benchgate.get_budget("vibe", ghost)


class TestRun(unittest.TestCase):
    def test_within_budget(self):
        r = benchgate.run_bench(
            "cohort-replay-5", _work(10),
            _clock(iter(itertools.count(0, 10))))
        self.assertTrue(r["within_budget"])
        self.assertEqual(len(r["samples"]), 5)
        self.assertEqual(r["p99_ms"], 10)

    def test_miss_escalates_named(self):
        r = benchgate.run_bench(
            "payload-write", _work(10),
            _clock(iter(itertools.count(0, 500))))
        self.assertFalse(r["within_budget"])
        self.assertIn("payload-write", r["escalation"])
        self.assertIn("500", r["escalation"])

    def test_non_callable_refuses(self):
        with self.assertRaises(benchgate.BenchError):
            benchgate.run_bench("payload-write", None, _clock(
                iter(itertools.count())))

    def test_deterministic(self):
        def run():
            return benchgate.run_bench(
                "vector-scan-1k", _work(50),
                _clock(iter(itertools.count(0, 20))))
        self.assertEqual(run(), run())


class TestCensus(unittest.TestCase):
    def test_posture_and_census(self):
        self.assertFalse(any(benchgate.POSTURE.values()))
        c = benchgate.census()
        self.assertEqual(c["package"], "benchgate")
        self.assertEqual(c["operation_count"], 3)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
