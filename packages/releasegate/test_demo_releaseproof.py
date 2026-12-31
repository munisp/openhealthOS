"""Tests for the ReleaseProof demo payload."""

import unittest

import demo_releaseproof
import releasegate
import xrelease


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_releaseproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "releaseproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_releaseproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_live_recipient(self):
        amber = [d for d in self.body["drills"] if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"],
                         "live-recipient-endpoint-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "releasegate-controlled-releases")
        self.assertEqual(m["port"], "packages/releasegate")
        self.assertIn("xrelease controlled-release-report",
                      m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = xrelease.controlled_release_report()
        self.assertEqual(rep["engine"],
                         "releasegate:" + releasegate.VERSION)

    def test_census_drill_matches_live_census(self):
        body = demo_releaseproof.run_demo()
        self.assertEqual(body["drills"][7]["census"],
                         releasegate.census())

    def test_posture_all_false(self):
        self.assertFalse(any(releasegate.POSTURE.values()))

    def test_adopted_from_birth(self):
        self.assertIn("wave 69", releasegate.ADOPTED_FROM_BIRTH)


if __name__ == "__main__":
    unittest.main()
