"""Demo tests for reviewproof (ADR-0111)."""
import json
import os
import unittest

import demo_reviewgate
import reviewgate
import medgemma


class TestDemoDeterminism(unittest.TestCase):
    def test_run_demo_byte_identical(self):
        a = demo_reviewgate.run_demo()
        b = demo_reviewgate.run_demo()
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_stamp_matches_body(self):
        import hashlib
        body = demo_reviewgate.run_demo()
        sha = body.pop("sha256")
        recomputed = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, recomputed)


class TestStampContract(unittest.TestCase):
    def test_compact_contract(self):
        body = demo_reviewgate.run_demo()
        self.assertEqual(body["self_integrity"]["contract"], "compact")
        self.assertEqual(body["demo"], "reviewproof-demo@1.0.0")


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_reviewgate.run_demo()
        cls.drills = {d["name"]: d for d in cls.body["drills"]}

    def test_drill_names_and_severities(self):
        self.assertEqual(
            [d["name"] for d in self.body["drills"]],
            demo_reviewgate.TRUTH["drill_names"])
        self.assertEqual(
            [d["severity"] for d in self.body["drills"]],
            ["green", "green", "green", "green", "green",
             "amber", "green", "green"])

    def test_kinds_drill(self):
        d = self.drills["kinds-are-closed-data"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["kind_ids"], ["citation-span", "computation",
                                         "retrieval-binding"])
        self.assertIn("citation-span", d["unknown_refusal"])

    def test_unreviewable_drill(self):
        d = self.drills["unreviewable-output-refuses"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("R4.6", d["refusal"])

    def test_stripped_drill(self):
        d = self.drills["stripped-provenance-refuses"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("excerpt_sha256", d["refusal"])

    def test_memory_drill(self):
        d = self.drills["memory-is-not-evidence"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("ungrounded", d["refusal"])

    def test_four_eyes_drill(self):
        d = self.drills["author-never-reviews-own"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("four-eyes", d["self_review_refusal"])

    def test_live_review_drill_amber(self):
        d = self.drills["live-review-unverified"]
        self.assertEqual(d["fate"], "amber")
        self.assertFalse(d["weights_present"])

    def test_adoption_drill(self):
        d = self.drills["adoption-real-medgemma-review-report"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["unreviewable"], 0)
        self.assertEqual(d["kinds_seen"], ["citation-span",
                                           "computation",
                                           "retrieval-binding"])

    def test_census_drill(self):
        d = self.drills["census"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(len(d["posture"]), 6)


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_adopts(self):
        self.assertEqual(medgemma.__version__, "2.0.0")
        report = medgemma.review_report()
        self.assertEqual(report["unreviewable"], 0)
        census = medgemma.census()
        self.assertEqual(census["review"]["engine"], "reviewgate")
        self.assertEqual(reviewgate.census()["adopters"],
                         ["packages/medgemma"])


class TestPayloadWritten(unittest.TestCase):
    def test_out_path(self):
        self.assertTrue(demo_reviewgate.OUT.endswith(
            os.path.join("apps", "pwa", "reviewproof.json")))


if __name__ == "__main__":
    unittest.main()
