"""Tests for the DoseProof demo payload."""

import json
import os
import unittest

import demo_doseproof
import medgemma
import dosegate


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_doseproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "doseproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_doseproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        severities = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(severities, ["green", "green", "green",
                                      "green", "green", "amber",
                                      "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_declared_adjustment(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"],
                         "adjustment-is-declared-never-inferred")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "dosegate-dose-verification")
        self.assertEqual(m["port"], "packages/dosegate")
        self.assertIn("medgemma@2.4.0", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        report = medgemma.dose_report()
        self.assertEqual(report["engine"], "dosegate:dosegate@1.0.0")
        self.assertEqual(medgemma.__version__, "2.4.0")
        self.assertEqual(report["escalated"], ["dose-0002"])
        self.assertEqual(report["overridden_count"], 0)
        self.assertEqual(report["capped_cases"], ["dose-0002"])
        self.assertEqual(len(report["audits"]), 2)

    def test_census_drill_pins(self):
        drill = [d for d in demo_doseproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/medgemma"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 53 (ADR-0117)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["drug_count"], 3)

    def test_cap_drill_flags_never_silent(self):
        drill = [d for d in demo_doseproof.run_demo()["drills"]
                 if d["name"]
                 == "cap-is-data-flagged-never-silent"][0]
        self.assertIs(drill["dose"]["capped"], True)
        self.assertEqual(drill["dose"]["cap_mg"], 1000.0)
        self.assertEqual(drill["dose"]["dose_mg"], 1000.0)

    def test_verify_drill_names_delta(self):
        drill = [d for d in demo_doseproof.run_demo()["drills"]
                 if d["name"] == "gate-verifies-never-overrides"][0]
        self.assertEqual(drill["disagree"]["delta_mg"], 30.0)
        self.assertIs(drill["disagree"]["overridden"], False)
        self.assertIs(drill["agree"]["overridden"], False)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_doseproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_doseproof.OUT):
            with open(demo_doseproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
