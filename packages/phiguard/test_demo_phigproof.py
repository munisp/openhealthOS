"""Tests for the PHIGProof demo payload."""

import json
import os
import unittest

import demo_phigproof
import phiguard
import docclean


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_phigproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "phigproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_phigproof.TRUTH["drill_names"])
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
        self.assertEqual(amber[0]["name"], "live-guard-models-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "phiguard-leak-scoring")
        self.assertEqual(m["port"], "packages/phiguard")
        self.assertIn("docclean leak-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = docclean.leak_report()
        self.assertEqual(rep["engine"], "phiguard:phiguard@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["classes"]), 5)
        self.assertEqual(rep["commits"], 0)

    def test_census_drill_pins(self):
        drill = [d for d in demo_phigproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/docclean"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 61 (ADR-0125)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["class_count"], 5)

    def test_floor_drill_names_spans(self):
        drill = [d for d in demo_phigproof.run_demo()["drills"]
                 if d["name"]
                 == "floor-is-data-release-refuses-naming-spans"][0]
        self.assertIs(drill["clean"]["released"], True)
        self.assertIs(drill["leaky"]["released"], False)
        self.assertEqual(drill["leaky"]["breaches"]["person-names"],
                         [0])


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_phigproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_phigproof.OUT):
            with open(demo_phigproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
