"""Determinism and contract tests for the cdsproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_cdshooks  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_cdshooks.run_demo()
        second = demo_cdshooks.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_cdshooks.run_demo()
        self.assertEqual(body["demo"], "cdsproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_cdshooks.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_cdshooks.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_cdshooks.TRUTH["drill_names"])
        self.assertEqual(demo_cdshooks.TRUTH["severities"], SEVERITIES)

    def test_ratified_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["summary"],
                         "NEWS2 14 — high risk "
                         "(single-parameter 3: avpu)")
        self.assertEqual(drill["indicator"], "critical")
        self.assertEqual(drill["source"], "news2@1.0.0")
        self.assertEqual(drill["detail"], "Escalation criteria met.")

    def test_unratified_drill(self):
        drill = self.body["drills"][1]
        self.assertIn("proposed", drill["refusal"])
        self.assertIn("nobody owns", drill["refusal"])

    def test_prefetch_drill(self):
        drill = self.body["drills"][2]
        self.assertIn("vitals", drill["refusal"])
        self.assertIn("wrong card", drill["refusal"])

    def test_four_eyes_drill(self):
        drill = self.body["drills"][3]
        self.assertIn("never ratifies", drill["self_ratify_refusal"])
        self.assertEqual(drill["ratified_by"], "dr-bello")
        self.assertEqual(drill["discoverable"], ["news2-early-warning"])

    def test_absence_drill(self):
        drill = self.body["drills"][4]
        self.assertIn("unknown hook", drill["hook_refusal"])
        self.assertIn("not a card", drill["card_refusal"])
        self.assertIn("unrated is not clearance",
                      drill["unrated_summary"])

    def test_live_drill_stated_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertIn("weights absent", drill["refusal"])
        self.assertFalse(drill["weights_present"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["task"], "cds-suggestion-draft")
        self.assertEqual(drill["indicator"], "critical")
        self.assertEqual(drill["reasoning_engine"],
                         "cdshooks:cdshooks@1.0.0")

    def test_census_drill(self):
        drill = self.body["drills"][7]
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["services"], 3)
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["posture"],
                         {"unknown_hook_served": False,
                          "unratified_served": False,
                          "prefetch_improvised": False,
                          "auto_executes": False})


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_cdshooks.main()
        with open(demo_cdshooks.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "cdsproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
