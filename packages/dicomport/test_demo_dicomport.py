"""Determinism and contract tests for the dicomproof demo (ADR-0098)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_dicomport  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_dicomport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_dicomport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_dicomport.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "dicomproof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_dicomport.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_dicomport.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_dicomport.TRUTH["severities"])
        self.assertEqual(demo_dicomport.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_dicomport.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_eight_drills_exact_severities(self):
        body = demo_dicomport.run_demo()
        self.assertEqual(len(body["drills"]), 8)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_tags_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "tags-pass-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertEqual(drill["rows"], 7)
        self.assertTrue(drill["digests_match"])
        self.assertEqual(drill["transfer_syntax"],
                         "1.2.840.10008.1.2.1")

    def test_violations_all_named(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "violations-named-row-column-rule")
        self.assertEqual(drill["verdict"], "fail")
        self.assertTrue(drill["all_named"])
        self.assertTrue(drill["duplicate_names_first_row"])
        self.assertTrue(drill["absence_named"])
        self.assertEqual(drill["empty_tags"], ["Modality"])

    def test_container_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "container-refused-never-sniffed")
        self.assertTrue(drill["noise_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertTrue(drill["str_refused"])

    def test_transfer_syntax_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] ==
                     "transfer-syntax-declared-never-sniffed")
        self.assertTrue(drill["implicit_refused_names_uid"])
        self.assertTrue(drill["bigendian_refused_names_uid"])
        self.assertTrue(drill["deflated_refused_names_uid"])
        self.assertTrue(drill["pinned_passes_stated"])
        self.assertEqual(drill["transfer_syntax_selection"],
                         "declared in the file-meta group, never "
                         "sniffed")

    def test_pixels_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "pixels-never-data")
        self.assertEqual(drill["pixel_bytes"], 512)
        self.assertEqual(drill["pixel_frames"], 1)
        self.assertFalse(drill["pixels_extracted"])
        self.assertTrue(drill["row_judgement_same_digest"])
        self.assertTrue(drill["source_difference_named"])
        self.assertTrue(drill["pixel_only_refused"])
        self.assertTrue(drill["encapsulated_refused"])

    def test_sequence_binary_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "sequences-and-binary-refused")
        self.assertTrue(drill["sequence_refused"])
        self.assertTrue(drill["tag_named"])
        self.assertTrue(drill["binary_refused"])
        self.assertTrue(drill["vr_named"])
        self.assertFalse(drill["sequences_flattened"])

    def test_absence_drill_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "absence-is-not-a-value")
        self.assertEqual(drill["absent_tags"], ["StudyInstanceUID"])
        self.assertTrue(drill["absence_named_in_source"])
        self.assertTrue(drill["absence_named_in_violations"])
        self.assertEqual(drill["verdict"], "fail")

    def test_adoption_census_ten_sites_green(self):
        body = demo_dicomport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-ten-sites")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["sites_count"], 10)
        self.assertEqual(drill["adopted_count"], 10)
        self.assertTrue(drill["dicomport_named"])
        self.assertTrue(drill["all_adopted"])
        self.assertIn("ADR-0099", drill["remainder"])

    def test_registry_scope_counts_pinned(self):
        body = demo_dicomport.run_demo()
        self.assertEqual(body["registry_scope"]["entries"], 10)
        self.assertEqual(body["registry_scope"]["kinds"], 10)
        self.assertTrue(body["registry_scope"]["fail_closed"])

    def test_adapter_bridge_census_in_payload(self):
        body = demo_dicomport.run_demo()
        bridge = body["adapter"]["bridge"]
        self.assertEqual(bridge["adapter"], "stdlib-cleanroom")
        self.assertIn("pydicom", bridge["refused_dependency"])
        self.assertFalse(bridge["extracts_pixels"])
        self.assertFalse(bridge["flattens_sequences"])
        self.assertEqual(body["mechanism"]["name"],
                         "dicomport-cleanroom-bridge")

    def test_doctrine_lines_pinned(self):
        body = demo_dicomport.run_demo()
        self.assertEqual(len(body["doctrine"]), 6)
        joined = " ".join(body["doctrine"])
        self.assertIn("dependency purity", joined)
        self.assertIn("pixel data is never data", joined)
        self.assertIn("absence is not a value", joined)
        self.assertIn("sequences are never flattened", joined)
        self.assertIn("10 sites", joined)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_dicomport.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_dicomport.OUT):
            with open(demo_dicomport.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
