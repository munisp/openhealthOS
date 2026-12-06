"""Determinism and contract tests for the medproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_medgemma  # noqa: E402
import medgemma  # noqa: E402

SEVERITIES = ["green", "green", "green", "amber", "green",
              "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_medgemma.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_medgemma.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_medgemma.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "medproof-demo@1.8.0")

    def test_truth_pins_match_payload(self):
        body = demo_medgemma.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_medgemma.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_medgemma.TRUTH["severities"])
        self.assertEqual(demo_medgemma.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_medgemma.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_seven_drills_exact_severities(self):
        body = demo_medgemma.run_demo()
        self.assertEqual(len(body["drills"]), 7)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_weights_absent_is_amber_and_stated(self):
        body = demo_medgemma.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "weights-absent-stated")
        self.assertTrue(drill["live_refused"])
        self.assertTrue(drill["names_licence"])
        self.assertTrue(drill["never_vendored"])
        self.assertTrue(drill["no_silent_fallback"])
        self.assertFalse(drill["weights_present"])

    def test_draft_only_everywhere(self):
        body = demo_medgemma.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "draft-only-never-commits")
        self.assertTrue(drill["commit_refused"])
        self.assertTrue(drill["names_writegate"])
        self.assertTrue(drill["all_entries_draft_only"])

    def test_tier_policy_green(self):
        body = demo_medgemma.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "tier-policy-enforced")
        self.assertTrue(drill["ehr_refusal_names_hub"])
        self.assertTrue(drill["agentic_refusal_names_evidence"])

    def test_registry_pinning_green(self):
        body = demo_medgemma.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "artifact-registry-pinning")
        self.assertTrue(drill["pin_matches"])
        self.assertTrue(drill["uppercase_digest_refused"])
        self.assertTrue(drill["unknown_format_refused"])

    def test_drift_and_sampling_stated(self):
        body = demo_medgemma.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "drift-named-sampling-stated")
        self.assertEqual(drill["drift_layer"], "config")
        self.assertEqual(drill["drift_severity"], "red")
        self.assertEqual(drill["sampling_status"], "sampling-config")
        self.assertEqual(drill["sampling_severity"], "amber")

    def test_adapter_census_in_payload(self):
        body = demo_medgemma.run_demo()
        self.assertEqual(body["adapter"]["adapter_declared"],
                         medgemma.ADAPTER)
        self.assertEqual(body["adapter"]["licence"]["name"], "HAI-DEF")
        self.assertFalse(body["adapter"]["licence"]["vendored"])
        self.assertFalse(body["adapter"]["weights_present"])
        self.assertEqual(body["adapter"]["tier_count"], 4)
        self.assertEqual(body["adapter"]["entry_count"], 10)
        self.assertEqual(body["mechanism"]["licence"], "HAI-DEF")


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_medgemma.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_medgemma.OUT):
            with open(demo_medgemma.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
