"""Determinism and contract tests for the docxproof demo (ADR-0095)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_docxport  # noqa: E402
import docxport  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_docxport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_docxport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_docxport.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "docxproof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_docxport.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_docxport.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_docxport.TRUTH["severities"])
        self.assertEqual(demo_docxport.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_docxport.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_seven_drills_exact_severities(self):
        body = demo_docxport.run_demo()
        self.assertEqual(len(body["drills"]), 7)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_document_deterministic_drill_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "document-passes-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertTrue(drill["digests_match"])
        self.assertEqual(drill["table"], 0)
        self.assertEqual(
            drill["table_selection"],
            "implicit (single-table document, stated)")

    def test_violations_drill_all_named(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "violations-named-row-column-rule")
        self.assertEqual(drill["verdict"], "fail")
        self.assertTrue(drill["all_named"])
        self.assertTrue(drill["absence_named"])
        self.assertTrue(drill["separator_refused"])
        self.assertTrue(drill["range_named"])
        self.assertTrue(drill["duplicate_names_first_row"])
        self.assertTrue(drill["extra_column_refused"])
        self.assertTrue(drill["enum_named"])

    def test_legacy_refusal_drill_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "legacy-doc-refused")
        self.assertTrue(drill["ole2_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertTrue(drill["noise_refused"])

    def test_multi_table_drill_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "multi-table-declared-never-guessed")
        self.assertTrue(drill["refused_without_table"])
        self.assertTrue(drill["names_both_tables"])
        self.assertTrue(drill["declared_table_passes"])
        self.assertEqual(drill["table_selection"], "declared")

    def test_merged_cells_drill_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"]
                     == "merged-cells-refused-never-flattened")
        self.assertTrue(drill["gridspan_refused"])
        self.assertTrue(drill["gridspan_names_row"])
        self.assertTrue(drill["vmerge_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertFalse(drill["flattens_merges"])

    def test_prose_drill_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "paragraphs-are-prose-never-data")
        self.assertEqual(drill["prose_paragraphs"], 2)
        self.assertFalse(drill["paragraphs_extracted"])
        self.assertTrue(drill["row_judgement_same_digest"])
        self.assertTrue(drill["source_difference_named"])
        self.assertTrue(drill["prose_only_refused"])

    def test_adoption_census_seven_sites_green(self):
        body = demo_docxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-seven-sites")
        self.assertEqual(drill["sites_count"], 7)
        self.assertEqual(drill["adopted_count"], 7)
        self.assertTrue(drill["docxport_named"])
        self.assertTrue(drill["all_adopted"])
        self.assertIn("ADR-0096", drill["remainder"])

    def test_adapter_block_carries_bridge_census(self):
        body = demo_docxport.run_demo()
        self.assertEqual(body["adapter"]["adapter"], "stdlib-cleanroom")
        self.assertEqual(
            body["adapter"]["bridge"]["adapter"], "stdlib-cleanroom")
        self.assertEqual(body["adapter"]["bridge"]["version"],
                         docxport.__version__)
        self.assertFalse(body["adapter"]["bridge"]["extracts_paragraphs"])
        self.assertFalse(body["adapter"]["bridge"]["flattens_merges"])

    def test_registry_scope_counts_pinned(self):
        body = demo_docxport.run_demo()
        self.assertEqual(body["registry_scope"]["entries"], 7)
        self.assertEqual(body["registry_scope"]["kinds"], 10)
        self.assertTrue(body["registry_scope"]["fail_closed"])

    def test_mechanism_and_doctrine_present(self):
        body = demo_docxport.run_demo()
        self.assertEqual(body["mechanism"]["name"],
                         "docxport-cleanroom-bridge")
        self.assertEqual(len(body["doctrine"]), 6)


class TestFileEmission(unittest.TestCase):
    def test_out_path_points_at_pwa(self):
        self.assertTrue(demo_docxport.OUT.endswith(
            os.path.join("apps", "pwa", "docxproof.json")))

    def test_emitted_file_matches_run(self):
        if not os.path.exists(demo_docxport.OUT):
            self.skipTest("payload not emitted yet — main() writes it")
        with open(demo_docxport.OUT, "r", encoding="utf-8") as handle:
            disk = handle.read()
        live = json.dumps(demo_docxport.run_demo(), sort_keys=True,
                          separators=(",", ":"))
        self.assertEqual(disk, live)


if __name__ == "__main__":
    unittest.main()
