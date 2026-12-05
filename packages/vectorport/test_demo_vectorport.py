"""Tests for the vectorproof demo surface (ADR-0101)."""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import demo_vectorport  # noqa: E402

SEVERITIES = ["green", "green", "green", "green", "green", "amber",
              "green", "green"]


class TestDemoDeterminism(unittest.TestCase):
    def test_two_runs_byte_identical(self):
        first = demo_vectorport.run_demo()
        second = demo_vectorport.run_demo()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))
        self.assertEqual(first["sha256"], second["sha256"])

    def test_version_and_clock_pinned(self):
        body = demo_vectorport.run_demo()
        self.assertEqual(body["demo"], "vectorproof-demo@1.0.0")
        self.assertEqual(body["generated_at"], "2026-12-06T00:00:00Z")


class TestStampContract(unittest.TestCase):
    def test_sha_over_compact_body(self):
        body = demo_vectorport.run_demo()
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_vectorport.run_demo()

    def test_eight_drills_exact_severities(self):
        self.assertEqual(len(self.body["drills"]), 8)
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         SEVERITIES)
        self.assertEqual([d["name"] for d in self.body["drills"]],
                         demo_vectorport.TRUTH["drill_names"])
        self.assertEqual(demo_vectorport.TRUTH["severities"], SEVERITIES)

    def test_exact_knn_drill(self):
        drill = self.body["drills"][0]
        self.assertTrue(drill["same_rebuild_digest"])
        self.assertTrue(drill["same_query_bytes"])
        self.assertEqual(drill["top_hit"]["rank"], 1)
        self.assertIn("score desc, id asc", drill["tie_break"])

    def test_dims_drill(self):
        drill = self.body["drills"][1]
        self.assertTrue(drill["short_refused"])
        self.assertTrue(drill["long_refused"])

    def test_metric_drill(self):
        drill = self.body["drills"][2]
        self.assertTrue(drill["unknown_metric_refused"])
        self.assertEqual(set(drill["score_semantics"]),
                         {"cosine", "l2", "dot"})

    def test_clean_numbers_drill(self):
        drill = self.body["drills"][3]
        self.assertTrue(drill["nan_refused"])
        self.assertTrue(drill["inf_refused"])
        self.assertTrue(drill["bool_refused"])
        self.assertTrue(drill["zero_norm_refused"])

    def test_absence_drill(self):
        drill = self.body["drills"][4]
        self.assertTrue(drill["empty_stated"])
        self.assertTrue(drill["delete_absent_refused"])
        self.assertTrue(drill["truncation_stated"])
        self.assertTrue(drill["duplicate_refused"])
        self.assertTrue(drill["declared_upsert_works"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = next(d for d in self.body["drills"]
                     if d["name"] == "adoption-census-one-site")
        self.assertEqual(drill["severity"], "amber")
        self.assertTrue(drill["mjepa_runs_through_index"])
        self.assertEqual(drill["index_engine"], "stdlib-exact")
        self.assertEqual(drill["match_count"], 3)
        self.assertEqual(drill["adopter_count"], 1)
        self.assertEqual(drill["adopters"], ["packages/mjepa"])
        self.assertEqual(len(drill["remainder"]), 2)

    def test_media_drill(self):
        drill = next(d for d in self.body["drills"]
                     if d["name"] == "vectors-never-media")
        self.assertTrue(drill["media_refused"])
        self.assertTrue(drill["persist_refused"])
        self.assertEqual(drill["posture"],
                         {"approximate_nn": False,
                          "extracts_media": False,
                          "persists_vectors": False})

    def test_census_drill(self):
        drill = next(d for d in self.body["drills"] if d["name"] == "census")
        self.assertEqual(drill["adapter"], "stdlib-exact")
        self.assertEqual(drill["entry_count"], 3)
        self.assertEqual(drill["adopted_count"], 1)
        self.assertEqual(drill["remainder_count"], 2)


class TestFileEmission(unittest.TestCase):
    def test_main_writes_payload(self):
        demo_vectorport.main()
        with open(demo_vectorport.OUT, encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "vectorproof-demo@1.0.0")
        self.assertEqual(len(on_disk["drills"]), 8)


if __name__ == "__main__":
    unittest.main()
