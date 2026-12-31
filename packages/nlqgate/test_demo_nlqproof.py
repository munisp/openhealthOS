"""Tests for the NlqProof demo payload."""

import unittest

import demo_nlqproof
import nlqgate
import trialmatch


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_nlqproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "nlqproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_nlqproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_live_nlu(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"], "live-nlu-model-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "nlqgate-declared-parses")
        self.assertEqual(m["port"], "packages/nlqgate")
        self.assertIn("trialmatch nlq-cohort-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = trialmatch.nlq_cohort_report()
        self.assertEqual(rep["engine"], "nlqgate:" + nlqgate.VERSION)

    def test_census_drill_matches_live_census(self):
        body = demo_nlqproof.run_demo()
        self.assertEqual(body["drills"][7]["census"], nlqgate.census())

    def test_posture_all_false(self):
        self.assertFalse(any(nlqgate.POSTURE.values()))

    def test_adopted_from_birth(self):
        self.assertIn("wave 70", nlqgate.ADOPTED_FROM_BIRTH)


if __name__ == "__main__":
    unittest.main()
