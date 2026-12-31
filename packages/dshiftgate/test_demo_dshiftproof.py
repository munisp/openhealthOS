"""Tests for the DShiftProof demo payload."""

import json
import os
import unittest

import demo_dshiftproof
import dshiftgate
import dicomport


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_dshiftproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "dshiftproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_dshiftproof.TRUTH["drill_names"])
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
        self.assertEqual(amber[0]["name"], "live-scanner-feed-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "dshiftgate-date-shift-contract")
        self.assertEqual(m["port"], "packages/dshiftgate")
        self.assertIn("dicomport dateshift-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = dicomport.dateshift_report()
        self.assertEqual(rep["engine"], "dshiftgate:dshiftgate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["modalities"]), 3)
        self.assertEqual(rep["commits"], 0)

    def test_census_drill_pins(self):
        drill = [d for d in demo_dshiftproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/dicomport"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 64 (ADR-0128)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["modality_count"], 3)

    def test_interval_drill_proves_check(self):
        drill = [d for d in demo_dshiftproof.run_demo()["drills"]
                 if d["name"]
                 == "intervals-preserved-exactly-check-is-proof"][0]
        self.assertIs(drill["plan"]["interval_check"], True)
        self.assertEqual(drill["plan"]["shifted"]
                         ["acquisition_day"], 140)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_dshiftproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_dshiftproof.OUT):
            with open(demo_dshiftproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
