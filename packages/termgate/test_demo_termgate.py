"""Tests for the termproof demo surface (ADR-0108)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..",
                                "medgemma"))

import demo_termgate  # noqa: E402
import termgate  # noqa: E402
import medgemma  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_termgate.run_demo()
        second = demo_termgate.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_termgate.run_demo()
        self.assertEqual(body["demo"], "termproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_termgate.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_termgate.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_termgate.TRUTH["drill_names"])
        self.assertEqual(demo_termgate.TRUTH["severities"],
                         SEVERITIES)

    def test_fates_match_severities_except_stated_amber(self):
        for drill in self.body["drills"]:
            if drill["severity"] == "amber":
                self.assertEqual(drill["fate"], "amber")
            else:
                self.assertEqual(drill["fate"], drill["severity"])

    def test_terms_acceptance_recorded_four_eyes(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["recorded"]["accepted_by"], "dr-amina")
        self.assertEqual(drill["recorded"]["witnessed_by"], "dr-bello")
        self.assertIn("four-eyes", drill["self_witness_refusal"])
        self.assertIn("terms unrecorded",
                      drill["unrecorded_refusal"])

    def test_kill_switch_refusal_names_reason(self):
        drill = self.body["drills"][1]
        self.assertFalse(drill["deactivated"]["active"])
        self.assertIn("licensor termination notice",
                      drill["serve_refusal"])
        self.assertTrue(any("zero copies remain" in s
                            for s in drill["deletion_steps"]))

    def test_language_gate_names_untested(self):
        drill = self.body["drills"][3]
        self.assertIn("yo", drill["untested_refusal"])
        self.assertEqual(drill["tested"], ["en"])

    def test_image_gate_routes_retained(self):
        drill = self.body["drills"][4]
        self.assertEqual(drill["retained_route"],
                         "medgemma-1.x-image")
        self.assertEqual(drill["evidence_gate"], "passed")

    def test_vendor_claims_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertEqual(len(drill["claims"]), 4)
        self.assertTrue(drill["all_unverified"])
        self.assertFalse(drill["weights_present"])

    def test_census_posture_and_adoption(self):
        drill = self.body["drills"][7]
        self.assertTrue(all(v is False
                            for v in drill["posture"].values()))
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 44 (ADR-0108)")


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_deployment_report_recomputed(self):
        body = demo_termgate.run_demo()
        drill = body["drills"][6]
        report = medgemma.deployment_report()
        self.assertTrue(drill["terms_accepted"])
        self.assertEqual(drill["kill_switch"], "armed")
        self.assertEqual(report["notice"], termgate.NOTICE)
        self.assertEqual(len(report["image_gates_routed"]), 3)
        self.assertEqual(medgemma.DEPLOYMENT["adopted_from_birth"],
                         "wave 44 (ADR-0108)")
        self.assertEqual(medgemma.__version__, "2.3.0")
        census_dep = medgemma.census()["deployment"]
        self.assertEqual(census_dep["engine"], "termgate")
        self.assertEqual(census_dep["engine_version"],
                         termgate.VERSION)


if __name__ == "__main__":
    unittest.main()
