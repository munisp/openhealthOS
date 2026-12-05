"""Tests for the groundproof demo surface (ADR-0102)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_groundcite  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "green",
              "amber", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_groundcite.run_demo()
        second = demo_groundcite.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_groundcite.run_demo()
        self.assertEqual(body["demo"], "groundproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_groundcite.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_groundcite.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_groundcite.TRUTH["drill_names"])
        self.assertEqual(demo_groundcite.TRUTH["severities"], SEVERITIES)

    def test_verifies_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["source_id"], "ng-malaria-guideline-2024")
        self.assertIn("first-line treatment", drill["excerpt"])
        self.assertEqual(len(drill["excerpt_sha256"]), 64)

    def test_fabricated_drill(self):
        drill = self.body["drills"][1]
        self.assertEqual(drill["severity"], "green")
        self.assertIn("fabricated", drill["refusal"])
        self.assertIn("ng-malaria-guideline-2024", drill["refusal"])
        self.assertIn("checksum is the contract", drill["refusal"])

    def test_unknown_source_drill(self):
        drill = self.body["drills"][2]
        self.assertEqual(drill["severity"], "green")
        self.assertIn("who-malaria-2023",
                      drill["unknown_source_refusal"])
        self.assertIn("ministry-htn-protocol-2025",
                      drill["unknown_source_refusal"])

    def test_coverage_drill(self):
        drill = self.body["drills"][3]
        self.assertEqual(drill["coverage"], "2/3")
        self.assertEqual(drill["ungrounded"], ["claim-3"])
        self.assertEqual(drill["claims_total"], 3)
        self.assertEqual(drill["claims_supported"], 2)

    def test_absence_drill(self):
        drill = self.body["drills"][4]
        self.assertIn("grounded in nothing", drill["empty_set_refusal"])
        self.assertIn("absence is not a passage",
                      drill["zero_span_refusal"])
        self.assertEqual(drill["empty_answer_verdict"], "stated-empty")

    def test_adoption_drill_proves_real_wiring(self):
        drill = next(d for d in self.body["drills"]
                     if d["name"] == "adoption-real-medgemma-grounded-qa")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["task"], "grounded-guideline-qa")
        self.assertEqual(drill["coverage"], "2/3")
        self.assertEqual(drill["ungrounded"], ["claim-3"])
        self.assertEqual(drill["grounding_engine"],
                         "groundcite:stdlib-exact")
        self.assertEqual(drill["citations_verified"], 2)

    def test_live_drill_stated_amber(self):
        drill = next(d for d in self.body["drills"]
                     if d["name"] == "live-grounding-unverified")
        self.assertEqual(drill["severity"], "amber")
        self.assertEqual(drill["fate"], "amber")
        self.assertTrue(drill["live_refusal"])

    def test_census_drill(self):
        drill = next(d for d in self.body["drills"] if d["name"] == "census")
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["adopter_count"], 1)
        self.assertTrue(drill["adopted_from_birth"])
        self.assertEqual(drill["posture"],
                         {"approximate_grounding": False,
                          "fetches_references": False,
                          "evidence_paraphrased": False,
                          "generates_confidence": False})


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_groundcite.main()
        with open(demo_groundcite.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "groundproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
