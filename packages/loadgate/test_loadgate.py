"""Tests for the loadgate rail (ADR-0149)."""

import unittest

import loadgate


def _noop(events):
    return events


class TestProfiles(unittest.TestCase):
    def test_profiles_closed_four_eyes(self):
        p = loadgate.get_profile("cohort-replay-100k")
        self.assertEqual(p["events"], 100000)
        self.assertEqual(p["samples"], 3)
        with self.assertRaises(loadgate.LoadError) as ctx:
            loadgate.get_profile("vibes-storm")
        self.assertIn("vibes-storm", str(ctx.exception))

    def test_ambient_clock_refuses(self):
        with self.assertRaises(loadgate.LoadError) as ctx:
            loadgate.run_load("payload-write-10k", _noop, "now")
        self.assertIn("injected", str(ctx.exception))

    def test_within_profile_passes(self):
        ticks = iter(range(0, 60, 10))  # 10ms per 10k events
        res = loadgate.run_load("payload-write-10k", _noop,
                                lambda: next(ticks))
        self.assertTrue(res["within_profile"])
        self.assertNotIn("escalation", res)
        self.assertEqual(res["min_eps_observed"], 1000.0)
        self.assertEqual(len(res["elapsed_ms"]), 3)

    def test_miss_escalates_named(self):
        ticks = iter(range(0, 6000, 1000))  # 1000ms per 1k = 1 eps
        res = loadgate.run_load("mesh-sync-1k-chw", _noop,
                                lambda: next(ticks))
        self.assertFalse(res["within_profile"])
        self.assertIn("mesh-sync-1k-chw", res["escalation"])
        self.assertIn("100", res["escalation"])

    def test_deterministic_replay(self):
        def run():
            ticks = iter(range(0, 300, 50))
            return loadgate.run_load("cohort-replay-100k", _noop,
                                     lambda: next(ticks))
        a, b = run(), run()
        self.assertEqual(a, b)

    def test_census(self):
        c = loadgate.census()
        self.assertEqual(c["profile_count"], 3)
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
