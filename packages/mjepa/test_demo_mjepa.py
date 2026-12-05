"""Determinism and contract tests for the mjepaproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_mjepa  # noqa: E402
import mjepa  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "amber",
              "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_mjepa.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_mjepa.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_mjepa.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")
        self.assertEqual(body["demo"], "mjepaproof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_mjepa.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_mjepa.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_mjepa.TRUTH["severities"])
        self.assertEqual(demo_mjepa.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_mjepa.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_eight_drills_exact_severities(self):
        body = demo_mjepa.run_demo()
        self.assertEqual(len(body["drills"]), 8)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_weights_absent_is_amber_and_stated(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "weights-absent-stated")
        self.assertTrue(drill["live_refused"])
        self.assertTrue(drill["names_no_checkpoints"])
        self.assertTrue(drill["never_vendored"])
        self.assertTrue(drill["no_silent_fallback"])
        self.assertFalse(drill["weights_present"])

    def test_features_never_verdicts(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "features-never-verdicts")
        self.assertTrue(drill["commit_refused"])
        self.assertTrue(drill["names_writegate"])
        self.assertTrue(drill["names_features"])
        self.assertTrue(drill["all_entries_draft_only"])
        self.assertTrue(drill["canned_outputs_draft"])

    def test_modality_gate_green(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "closed-modality-registry")
        self.assertTrue(drill["dicom_refusal_names_adr"])
        self.assertTrue(drill["unknown_refusal_names_candidates"])
        self.assertTrue(drill["mismatch_refusal_names_objective"])

    def test_posture_refusals_green(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "non-generative-non-training")
        self.assertTrue(drill["generation_refused"])
        self.assertTrue(drill["training_refused"])
        self.assertTrue(drill["finetune_refused"])
        self.assertEqual(drill["posture"],
                         {"generates": False, "trains_models": False,
                          "fine_tunes": False})

    def test_registry_pinning_green(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "artifact-registry-pinning")
        self.assertTrue(drill["pin_matches"])
        self.assertTrue(drill["uppercase_digest_refused"])
        self.assertTrue(drill["unknown_format_refused"])

    def test_encoders_never_sample(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "encoders-never-sample")
        self.assertTrue(drill["sampling_refused"])
        self.assertTrue(drill["sampling_names_encoder"])
        self.assertEqual(drill["drift_layer"], "config")
        self.assertEqual(drill["drift_severity"], "red")

    def test_census_green(self):
        body = demo_mjepa.run_demo()
        drill = next(d for d in body["drills"] if d["name"] == "census")
        self.assertEqual(drill["licence"]["name"], "MIT")
        self.assertFalse(drill["licence"]["weights_released"])
        self.assertFalse(drill["privacy"]["raw_media_egress"])
        self.assertEqual(drill["modality_count"], 3)
        self.assertEqual(drill["tier_count"], 2)
        self.assertEqual(drill["entry_count"], 5)

    def test_adapter_census_in_payload(self):
        body = demo_mjepa.run_demo()
        self.assertEqual(body["adapter"]["adapter_declared"],
                         mjepa.ADAPTER)
        self.assertEqual(body["adapter"]["licence"]["name"], "MIT")
        self.assertFalse(body["adapter"]["licence"]["vendored"])
        self.assertFalse(body["adapter"]["weights_present"])
        self.assertEqual(body["adapter"]["tier_count"], 2)
        self.assertEqual(body["adapter"]["entry_count"], 5)
        self.assertEqual(body["mechanism"]["licence"], "MIT")
        self.assertEqual(body["registry_scope"]["entries"], 5)
        self.assertEqual(body["registry_scope"]["tiers"], 2)
        self.assertEqual(body["registry_scope"]["modalities"], 3)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_mjepa.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_mjepa.OUT):
            with open(demo_mjepa.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
