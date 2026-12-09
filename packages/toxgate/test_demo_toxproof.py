"""Tests for the ToxProof demo payload."""

import json
import os
import unittest

import demo_toxproof
import medgemma
import toxgate


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_toxproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "toxproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_toxproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        severities = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(severities, ["green", "green", "green",
                                      "green", "green", "amber",
                                      "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_predictor(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"],
                         "live-predictor-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "toxgate-clintox-second-reader")
        self.assertEqual(m["port"], "packages/toxgate")
        self.assertIn("medgemma@2.3.0", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        report = medgemma.second_reader_report()
        self.assertEqual(report["engine"], "toxgate:toxgate@1.0.0")
        self.assertEqual(medgemma.__version__, "2.3.0")
        self.assertEqual(report["escalated"], ["compound-0002"])
        self.assertEqual(report["overruled_count"], 0)
        self.assertEqual(len(report["reviews"]), 2)

    def test_census_drill_pins(self):
        drill = [d for d in demo_toxproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 52 (ADR-0116)")
        self.assertEqual(len(drill["posture"]), 9)

    def test_suppression_drill_names_rule(self):
        drill = [d for d in demo_toxproof.run_demo()["drills"]
                 if d["name"]
                 == "suppressed-never-deleted-needs-rule"][0]
        self.assertEqual(
            drill["suppressed"][0]["suppressed_by"],
            "expected-tachycardia-on-salbutamol")
        self.assertIs(drill["suppressed"][0]["suppressed"], True)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_toxproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_toxproof.OUT):
            with open(demo_toxproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
