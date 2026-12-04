"""Determinism and contract tests for the pdfproof demo (ADR-0096)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_pdfport  # noqa: E402
import pdfport  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_pdfport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_pdfport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_pdfport.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "pdfproof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_pdfport.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_pdfport.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_pdfport.TRUTH["severities"])
        self.assertEqual(demo_pdfport.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_pdfport.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_seven_drills_exact_severities(self):
        body = demo_pdfport.run_demo()
        self.assertEqual(len(body["drills"]), 7)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_form_deterministic_drill_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "form-passes-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertTrue(drill["digests_match"])
        self.assertEqual(drill["fields"], 3)
        self.assertEqual(drill["field_order"],
                         "declared /Fields array order, never sorted")

    def test_violations_drill_all_named(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "violations-named-row-column-rule")
        self.assertEqual(drill["verdict"], "fail")
        self.assertTrue(drill["all_named"])
        self.assertTrue(drill["duplicate_names_first_row"])
        self.assertTrue(drill["regex_named"])
        self.assertTrue(drill["absence_named"])

    def test_encrypted_drill_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"]
                     == "encrypted-refused-operator-decrypts")
        self.assertTrue(drill["encrypted_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertTrue(drill["corrupt_refused"])
        self.assertTrue(drill["noise_refused"])

    def test_subset_refusals_drill_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "subset-refusals-named")
        self.assertTrue(drill["object_stream_refused"])
        self.assertTrue(drill["filter_refused"])
        self.assertTrue(drill["filter_named"])
        self.assertIn("PDF 1.4", drill["subset"])

    def test_prose_drill_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "prose-never-data")
        self.assertEqual(drill["text_runs"], 5)
        self.assertFalse(drill["text_extracted"])
        self.assertTrue(drill["row_judgement_same_digest"])
        self.assertTrue(drill["source_difference_named"])
        self.assertTrue(drill["scanned_refused"])

    def test_absence_drill_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "absence-is-not-a-value")
        self.assertEqual(drill["absent_fields"], ["empty_field"])
        self.assertTrue(drill["absence_named_in_source"])
        self.assertTrue(drill["absence_named_in_violations"])
        self.assertEqual(drill["verdict"], "fail")

    def test_adoption_census_eight_sites_green(self):
        body = demo_pdfport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-eight-sites")
        self.assertEqual(drill["sites_count"], 8)
        self.assertEqual(drill["adopted_count"], 8)
        self.assertTrue(drill["pdfport_named"])
        self.assertTrue(drill["all_adopted"])
        self.assertIn("ADR-0097", drill["remainder"])

    def test_adapter_block_carries_bridge_census(self):
        body = demo_pdfport.run_demo()
        self.assertEqual(body["adapter"]["adapter"], "stdlib-cleanroom")
        self.assertEqual(
            body["adapter"]["bridge"]["adapter"], "stdlib-cleanroom")
        self.assertEqual(body["adapter"]["bridge"]["version"],
                         pdfport.__version__)
        self.assertFalse(
            body["adapter"]["bridge"]["extracts_text_runs"])
        self.assertFalse(body["adapter"]["bridge"]["ocr_fallback"])

    def test_registry_scope_counts_pinned(self):
        body = demo_pdfport.run_demo()
        self.assertEqual(body["registry_scope"]["entries"], 8)
        self.assertEqual(body["registry_scope"]["kinds"], 10)
        self.assertTrue(body["registry_scope"]["fail_closed"])

    def test_mechanism_and_doctrine_present(self):
        body = demo_pdfport.run_demo()
        self.assertEqual(body["mechanism"]["name"],
                         "pdfport-cleanroom-bridge")
        self.assertEqual(len(body["doctrine"]), 6)


class TestFileEmission(unittest.TestCase):
    def test_out_path_points_at_pwa(self):
        self.assertTrue(demo_pdfport.OUT.endswith(
            os.path.join("apps", "pwa", "pdfproof.json")))

    def test_emitted_file_matches_run(self):
        if not os.path.exists(demo_pdfport.OUT):
            self.skipTest("payload not emitted yet — main() writes it")
        with open(demo_pdfport.OUT, "r", encoding="utf-8") as handle:
            disk = handle.read()
        live = json.dumps(demo_pdfport.run_demo(), sort_keys=True,
                          separators=(",", ":"))
        self.assertEqual(disk, live)


if __name__ == "__main__":
    unittest.main()
