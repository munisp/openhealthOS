"""Determinism and contract tests for the csvproof demo."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_csvpath  # noqa: E402
import csvpath  # noqa: E402

SEVERITIES = ["green", "green", "green", "green",
              "green", "green", "green", "green"]


class TestDeterminism(unittest.TestCase):
    def test_two_runs_same_bytes(self):
        a = json.dumps(demo_csvpath.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        b = json.dumps(demo_csvpath.run_demo(), sort_keys=True,
                       separators=(",", ":"))
        self.assertEqual(a, b)

    def test_clock_and_version_pinned(self):
        body = demo_csvpath.run_demo()
        self.assertEqual(body["generated_at"], "2026-12-05T00:00:00Z")
        self.assertEqual(body["demo"], "csvproof-demo@1.7.0")

    def test_truth_pins_match_payload(self):
        body = demo_csvpath.run_demo()
        self.assertEqual([d["name"] for d in body["drills"]],
                         demo_csvpath.TRUTH["drill_names"])
        self.assertEqual([d["severity"] for d in body["drills"]],
                         demo_csvpath.TRUTH["severities"])
        self.assertEqual(demo_csvpath.TRUTH["severities"], SEVERITIES)


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_csvpath.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestPayloadShape(unittest.TestCase):
    def test_eight_drills_exact_severities(self):
        body = demo_csvpath.run_demo()
        self.assertEqual(len(body["drills"]), 8)
        self.assertEqual([d["severity"] for d in body["drills"]],
                         SEVERITIES)

    def test_valid_file_drill_green(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "valid-file-passes-deterministic")
        self.assertEqual(drill["verdict"], "pass")
        self.assertTrue(drill["digests_match"])
        self.assertTrue(drill["bom_passes"])
        self.assertTrue(drill["bom_stated"])

    def test_violations_all_named(self):
        body = demo_csvpath.run_demo()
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

    def test_header_contract_green(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "header-contract-fail-closed")
        self.assertEqual(drill["verdict"], "fail")
        self.assertEqual(drill["missing"], ["beds"])
        self.assertTrue(drill["row_zero_named"])

    def test_encoding_drill_green(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "encoding-stated-never-guessed")
        self.assertTrue(drill["utf16_refused"])
        self.assertTrue(drill["names_doctrine"])
        self.assertTrue(drill["never_guessed"])

    def test_adoption_census_is_green_and_complete(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adoption-census-complete")
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["sites_count"], 10)
        self.assertEqual(drill["adopted_count"], 10)
        self.assertTrue(drill["all_sites_named"])
        self.assertTrue(drill["all_adopted"])

    def test_adopters_enforce_contract_green(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "adopters-enforce-contract")
        self.assertEqual(drill["severity"], "green")
        self.assertTrue(drill["vhpsp_refuses_coerced"])
        self.assertTrue(drill["names_violation"])
        self.assertTrue(drill["golden_csvs_pass"])
        self.assertTrue(drill["bridge_written_csvs_pass"])
        self.assertGreater(drill["golden_nodes_rows"], 0)
        self.assertGreater(drill["golden_edges_rows"], 0)

    def test_digest_pinning_green(self):
        body = demo_csvpath.run_demo()
        drill = next(d for d in body["drills"]
                     if d["name"] == "ruleset-digest-pinning")
        self.assertTrue(drill["pin_matches"])
        self.assertTrue(drill["uppercase_digest_refused"])
        self.assertTrue(drill["unknown_format_refused"])
        self.assertTrue(drill["edit_moves_pin"])

    def test_adapter_census_in_payload(self):
        body = demo_csvpath.run_demo()
        self.assertEqual(body["adapter"]["adapter"], csvpath.ADAPTER)
        self.assertEqual(body["adapter"]["kind_count"], 10)
        self.assertEqual(body["adapter"]["ruleset_count"], 10)
        self.assertIn("LGPL", body["adapter"]["refused_library"])
        self.assertEqual(body["mechanism"]["port"], "packages/csvpath")


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_csvpath.run_demo()
        expect = json.dumps(body, sort_keys=True, separators=(",", ":"))
        if os.path.exists(demo_csvpath.OUT):
            with open(demo_csvpath.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
