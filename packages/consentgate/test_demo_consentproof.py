"""Tests for the ConsentProof demo payload."""

import json
import os
import unittest

import demo_consentproof
import consentgate
import appmarket


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_consentproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"],
                         "consentproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names,
                         demo_consentproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_registry(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"],
                         "live-consent-registry-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"],
                         "consentgate-patient-consent-directives")
        self.assertEqual(m["port"], "packages/consentgate")
        self.assertIn("appmarket consent-gate-report",
                      m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = appmarket.consent_gate_report()
        self.assertEqual(rep["engine"],
                         "consentgate:consentgate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["purposes"]), 5)

    def test_census_drill_pins(self):
        drill = [d for d in demo_consentproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/appmarket"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 68 (ADR-0132)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["purpose_count"], 5)

    def test_verify_drill_proves_no_inference(self):
        drill = [d for d in demo_consentproof.run_demo()["drills"]
                 if d["name"]
                 == "verify-names-purpose-and-expiry-never-infers"][0]
        self.assertIs(drill["wrong_purpose"]["consented"], False)
        self.assertIs(drill["expired"]["consented"], False)
        self.assertIn("25", drill["expired"]["reason"])


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_consentproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        path = os.path.join(os.path.dirname(__file__), "..", "..",
                            "apps", "pwa", "consentproof.json")
        with open(path) as fh:
            on_disk = fh.read()
        self.assertEqual(on_disk, expect)


if __name__ == "__main__":
    unittest.main()
