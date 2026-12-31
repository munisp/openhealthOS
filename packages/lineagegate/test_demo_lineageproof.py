"""Tests for the LineageProof demo payload."""

import unittest

import demo_lineageproof
import lineagegate
import datasetforge


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_lineageproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "lineageproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_lineageproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_live_archive(self):
        amber = [d for d in self.body["drills"] if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"],
                         "live-source-archive-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "lineagegate-lineage-resolution")
        self.assertEqual(m["port"], "packages/lineagegate")
        self.assertIn("datasetforge lineage-resolution-report",
                      m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = datasetforge.lineage_resolution_report()
        self.assertEqual(rep["engine"],
                         "lineagegate:" + lineagegate.VERSION)

    def test_census_drill_matches_live_census(self):
        body = demo_lineageproof.run_demo()
        self.assertEqual(body["drills"][7]["census"],
                         lineagegate.census())

    def test_posture_all_false(self):
        self.assertFalse(any(lineagegate.POSTURE.values()))

    def test_adopted_from_birth(self):
        self.assertIn("wave 69", lineagegate.ADOPTED_FROM_BIRTH)


if __name__ == "__main__":
    unittest.main()
