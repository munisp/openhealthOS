"""Tests for the JourneyProof demo payload."""

import json
import os
import unittest

import demo_journeyproof
import journeygate
import panelcare


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_journeyproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "journeyproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_journeyproof.TRUTH["drill_names"])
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
        self.assertEqual(amber[0]["name"], "live-ehr-feed-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"],
                         "journeygate-patient-journey-intelligence")
        self.assertEqual(m["port"], "packages/journeygate")
        self.assertIn("panelcare journey-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = panelcare.journey_report()
        self.assertEqual(rep["engine"], "journeygate:journeygate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["models"]), 3)

    def test_census_drill_pins(self):
        drill = [d for d in demo_journeyproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/panelcare"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 65 (ADR-0129)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["model_count"], 3)
        self.assertEqual(drill["k_floor"], 5)

    def test_drop_off_drill_proves_naming(self):
        drill = [d for d in demo_journeyproof.run_demo()["drills"]
                 if d["name"] == "drop-off-named-never-hidden"][0]
        self.assertEqual(drill["analysis"]["drop_off"], "pnc")
        self.assertIs(drill["analysis"]["complete"], False)

    def test_variance_drill_proves_delta(self):
        drill = [d for d in demo_journeyproof.run_demo()["drills"]
                 if d["name"] == "variance-names-delta-days"][0]
        self.assertEqual(drill["variance"]["delivery"]["delta_days"], 5)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_journeyproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        path = os.path.join(os.path.dirname(__file__), "..", "..",
                            "apps", "pwa", "journeyproof.json")
        with open(path) as fh:
            on_disk = fh.read()
        self.assertEqual(on_disk, expect)


if __name__ == "__main__":
    unittest.main()
