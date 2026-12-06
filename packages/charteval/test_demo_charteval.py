"""Tests for the chartproof demo surface (ADR-0107)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "medgemma"))

import demo_charteval  # noqa: E402
import medgemma  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_charteval.run_demo()
        second = demo_charteval.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_charteval.run_demo()
        self.assertEqual(body["demo"], "chartproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_charteval.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_charteval.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_charteval.TRUTH["drill_names"])
        self.assertEqual(demo_charteval.TRUTH["severities"],
                         SEVERITIES)

    def test_severity_drill(self):
        drill = self.body["drills"][0]
        self.assertLess(drill["miss_severe"], drill["miss_mild"])
        self.assertEqual(drill["perfect"], 1.0)

    def test_chart_neutral_drill(self):
        drill = self.body["drills"][1]
        self.assertEqual(drill["chart_neutral"], 1.0)
        self.assertLess(drill["strict"], 1.0)
        self.assertLess(drill["hallucination"], 1.0)

    def test_splits_drill(self):
        drill = self.body["drills"][2]
        self.assertTrue(drill["deterministic"])
        self.assertTrue(drill["salt_changes_draws"])
        self.assertIn("sum to 1", drill["weights_refusal"])

    def test_denominators_drill(self):
        drill = self.body["drills"][3]
        self.assertIn("marketing", drill["n_zero_refusal"])
        self.assertEqual(drill["report"]["n"], 3)

    def test_floors_drill(self):
        drill = self.body["drills"][4]
        self.assertTrue(drill["below"]["verdict"].startswith(
            "below-physician-mean"))
        self.assertEqual(drill["below"]["gap"], -0.13)
        self.assertEqual(drill["above"]["verdict"],
                         "at-or-above-physician-mean")

    def test_live_benchmark_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertFalse(drill["weights_present"])

    def test_adoption_drill(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["tasks_scored"], 5)
        self.assertEqual(drill["min_denominator"], 3)
        self.assertEqual(drill["below_floor"], ["cds-suggestion-draft"])
        self.assertEqual(drill["cds_scores"], drill["cds_recomputed"])
        self.assertTrue(drill["cds_verdict"]["verdict"].startswith(
            "below-physician-mean"))
        self.assertEqual(drill["engine"],
                         "charteval:charteval@1.0.0")

    def test_census_drill(self):
        drill = self.body["drills"][7]
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 43 (ADR-0107)")
        self.assertEqual(drill["splits"], "patient-level")
        for flag in drill["posture"].values():
            self.assertFalse(flag)


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_eval_report_matches_fixture(self):
        report = medgemma.eval_report()
        self.assertEqual(report["tasks_scored"], 5)
        self.assertEqual(report["below_floor"],
                         ["cds-suggestion-draft"])
        cds = report["tasks"]["cds-suggestion-draft"]
        self.assertEqual(cds["scores"], [1.0, 0.8571, 0.4])
        self.assertEqual(cds["report"]["mean"], 0.7524)
        self.assertEqual(cds["verdict"]["physician_mean"], 0.8)
        self.assertEqual(medgemma.census()["evaluation"][
            "adopted_from_birth"], "wave 43 (ADR-0107)")


if __name__ == "__main__":
    unittest.main()
