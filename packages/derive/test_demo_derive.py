"""Tests for the deriveproof demo surface (ADR-0103)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_derive  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_derive.run_demo()
        second = demo_derive.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_derive.run_demo()
        self.assertEqual(body["demo"], "deriveproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_derive.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_derive.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_derive.TRUTH["drill_names"])
        self.assertEqual(demo_derive.TRUTH["severities"], SEVERITIES)

    def test_ratified_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["value"], 10)
        self.assertEqual(drill["components"],
                         {"respiration": 1, "coagulation": 2, "liver": 2,
                          "cardiovascular": 1, "cns": 2, "renal": 2})
        self.assertEqual(drill["grain"], "per-stay-per-day")
        self.assertEqual(len(drill["spec_fingerprint"]), 64)

    def test_unratified_drill(self):
        drill = self.body["drills"][1]
        self.assertEqual(drill["severity"], "green")
        self.assertIn("proposed", drill["refusal"])
        self.assertIn("placeholder", drill["refusal"])

    def test_four_eyes_drill(self):
        drill = self.body["drills"][2]
        self.assertIn("never ratifies", drill["self_ratify_refusal"])
        self.assertEqual(drill["ratified_by"], "dr-bello")
        self.assertEqual(drill["value_after_ratify"], 10)

    def test_absence_drill(self):
        drill = self.body["drills"][3]
        self.assertIn("absence is not a value", drill["sofa_refusal"])
        self.assertIn("gcs", drill["sofa_refusal"])
        self.assertIn("baseline_creatinine", drill["kdigo_refusal"])
        self.assertIn("BOTH culture and antibiotic",
                      drill["infection_refusal"])

    def test_range_drill(self):
        drill = self.body["drills"][4]
        self.assertFalse(drill["rigged_verdict"])
        self.assertTrue(drill["clean_verdict"])
        self.assertEqual(sorted(drill["checks_failed"]),
                         ["coverage", "no-duplicate-keys",
                          "value-range"])

    def test_charlson_drill_stated_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertEqual(drill["value"], 4)
        self.assertEqual(drill["conditions"],
                         ["copd", "myocardial-infarction"])
        self.assertIn("starter subset", drill["note"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = next(d for d in self.body["drills"]
                     if d["name"]
                     == "adoption-real-medgemma-clinical-score")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["task"], "clinical-score-draft")
        self.assertEqual(drill["value"], 10)
        self.assertEqual(drill["derivation_engine"],
                         "derive:derive@1.0.0")
        self.assertEqual(drill["grain"], "per-stay-per-day")

    def test_census_drill(self):
        drill = next(d for d in self.body["drills"] if d["name"] == "census")
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["specs"], 7)
        self.assertEqual(drill["implementations"], 7)
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["posture"],
                         {"unratified_computes": False,
                          "silent_defaults": False,
                          "generated_code_computes": False,
                          "output_trusted_unchecked": False})


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_derive.main()
        with open(demo_derive.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "deriveproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
