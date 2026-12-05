"""Determinism and contract tests for the imgproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_imgfinding  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_imgfinding.run_demo()
        second = demo_imgfinding.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_imgfinding.run_demo()
        self.assertEqual(body["demo"], "imgproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_imgfinding.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_imgfinding.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_imgfinding.TRUTH["drill_names"])
        self.assertEqual(demo_imgfinding.TRUTH["severities"], SEVERITIES)

    def test_bound_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["codes"],
                         ["cxr-consolidation", "cxr-pleural-effusion"])
        self.assertEqual(drill["bindings_verified"], 2)
        self.assertEqual(len(drill["source_sha256"]), 64)

    def test_fabricated_drill(self):
        drill = self.body["drills"][1]
        self.assertIn("cxr-0117", drill["refusal"])
        self.assertIn("checksum is the contract", drill["refusal"])

    def test_draft_drill(self):
        drill = self.body["drills"][2]
        self.assertIn("draft is not a diagnosis",
                      drill["draft_refusal"])
        self.assertEqual(drill["export_count"], 1)

    def test_four_eyes_drill(self):
        drill = self.body["drills"][3]
        self.assertIn("never ratifies", drill["self_ratify_refusal"])
        self.assertEqual(drill["ratified_by"], "dr-bello")
        self.assertEqual(drill["code"], "cxr-pneumothorax")

    def test_absence_drill(self):
        drill = self.body["drills"][4]
        self.assertIn("never freeform", drill["code_refusal"])
        self.assertIn("never guessed", drill["laterality_refusal"])
        self.assertIn("absence is not evidence",
                      drill["empty_refusal"])

    def test_live_drill_stated_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertIn("weights absent", drill["refusal"])
        self.assertFalse(drill["weights_present"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["task"], "image-finding-draft")
        self.assertEqual(drill["binding"], "verified")
        self.assertEqual(drill["evidence_engine"],
                         "imgfinding:1.0.0")

    def test_census_drill(self):
        drill = self.body["drills"][7]
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["codes"], 6)
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["posture"],
                         {"draft_is_diagnosis": False,
                          "confidence_scored": False,
                          "unbound_finding": False,
                          "fetches_images": False,
                          "laterality_guessed": False})


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_imgfinding.main()
        with open(demo_imgfinding.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "imgproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
