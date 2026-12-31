"""Tests for the FieldProof demo payload."""

import json
import os
import unittest

import demo_fieldproof
import fieldreview
import reviewgate


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_fieldproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "fieldproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_fieldproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_network(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"], "live-case-feed-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "fieldreview-field-hitl")
        self.assertEqual(m["port"], "packages/fieldreview")
        self.assertIn("reviewgate field-review-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = reviewgate.field_review_report()
        self.assertEqual(rep["engine"], "fieldreview:fieldreview@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["field_sets"]), 3)
        self.assertEqual(rep["commits"], 0)

    def test_census_drill_pins(self):
        drill = [d for d in demo_fieldproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/reviewgate"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 62 (ADR-0126)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["field_set_count"], 3)

    def test_ratchet_drill_names_noop(self):
        drill = [d for d in demo_fieldproof.run_demo()["drills"]
                 if d["name"]
                 == "reviewed-is-a-ratchet-never-resets"][0]
        self.assertIs(drill["plan"]["was_already"], True)
        self.assertIn("never resets", drill["plan"]["note"])


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_fieldproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_fieldproof.OUT):
            with open(demo_fieldproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
