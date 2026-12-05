"""Determinism and contract tests for the slidesproof demo (ADR-0097)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_pptxport  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_pptxport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_pptxport.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_pptxport.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "slidesproof-demo@1.0.0")

    def test_truth_pins_match_payload(self):
        body = demo_pptxport.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_pptxport.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_pptxport.TRUTH["severities"])
        self.assertEqual(demo_pptxport.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_pptxport.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_eight_drills_exact_severities(self):
        body = demo_pptxport.run_demo()
        self.assertEqual(len(body["drills"]), 8)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_table_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "table-passes-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertEqual(drill["rows"], 3)
        self.assertTrue(drill["digests_match"])
        self.assertEqual(drill["slide_selection"],
                         "single slide stated implicitly, never guessed")

    def test_violations_all_named(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "violations-named-row-column-rule")
        self.assertEqual(drill["verdict"], "fail")
        self.assertTrue(drill["all_named"])
        self.assertTrue(drill["duplicate_names_first_row"])
        self.assertTrue(drill["regex_named"])
        self.assertTrue(drill["absence_named"])

    def test_legacy_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "legacy-refused-operator-converts")
        self.assertTrue(drill["ole2_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertTrue(drill["macro_refused"])
        self.assertTrue(drill["macro_doctrine_named"])
        self.assertTrue(drill["noise_refused"])

    def test_declaration_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "declared-never-guessed")
        self.assertTrue(drill["slide_refused_names_inventory"])
        self.assertTrue(drill["declared_slide_passes"])
        self.assertTrue(drill["table_refused_names_inventory"])
        self.assertTrue(drill["declared_table_passes"])
        self.assertEqual(drill["slide_selection"],
                         "declared by operator")

    def test_prose_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "prose-never-data")
        self.assertEqual(drill["prose_paragraphs"], 6)
        self.assertFalse(drill["text_extracted"])
        self.assertTrue(drill["row_judgement_same_digest"])
        self.assertTrue(drill["source_difference_named"])
        self.assertTrue(drill["zero_tables_refused"])

    def test_merge_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "merges-refused-never-flattened")
        self.assertTrue(drill["merge_refused"])
        self.assertTrue(drill["kind_named"])
        self.assertTrue(drill["cell_named"])
        self.assertFalse(drill["merges_flattened"])

    def test_absence_drill_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "absence-is-not-a-value")
        self.assertEqual(drill["absent_cells"],
                         ["row 3 column indicator_value"])
        self.assertTrue(drill["absence_named_in_source"])
        self.assertTrue(drill["absence_named_in_violations"])
        self.assertEqual(drill["verdict"], "fail")

    def test_adoption_census_ten_sites_green(self):
        body = demo_pptxport.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-ten-sites")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["sites_count"], 10)
        self.assertEqual(drill["adopted_count"], 10)
        self.assertTrue(drill["pptxport_named"])
        self.assertTrue(drill["all_adopted"])
        self.assertIn("ADR-0097", drill["remainder"])

    def test_registry_scope_counts_pinned(self):
        body = demo_pptxport.run_demo()
        self.assertEqual(body["registry_scope"]["entries"], 10)
        self.assertEqual(body["registry_scope"]["kinds"], 10)
        self.assertTrue(body["registry_scope"]["fail_closed"])

    def test_adapter_bridge_census_in_payload(self):
        body = demo_pptxport.run_demo()
        bridge = body["adapter"]["bridge"]
        self.assertEqual(bridge["adapter"], "stdlib-cleanroom")
        self.assertIn("python-pptx", bridge["refused_dependency"])
        self.assertFalse(bridge["extracts_text_runs"])
        self.assertFalse(bridge["flattens_merges"])
        self.assertEqual(body["mechanism"]["name"],
                         "pptxport-cleanroom-bridge")

    def test_doctrine_lines_pinned(self):
        body = demo_pptxport.run_demo()
        self.assertEqual(len(body["doctrine"]), 6)
        joined = " ".join(body["doctrine"])
        self.assertIn("dependency purity", joined)
        self.assertIn("prose is never data", joined)
        self.assertIn("absence is not a value", joined)
        self.assertIn("merges are never flattened", joined)
        self.assertIn("10 sites", joined)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_pptxport.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_pptxport.OUT):
            with open(demo_pptxport.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
