"""Tests for the GuideProof demo payload."""

import unittest

import demo_guideproof
import guidegate
import cdshooks


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_guideproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "guideproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_guideproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_live(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertTrue(amber[0]["name"].startswith("live-"))
        self.assertTrue(amber[0]["name"].endswith("-unverified"))

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["port"], "packages/guidegate")

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = cdshooks.guideline_concordance_report()
        self.assertEqual(rep["engine"],
                         "guidegate:" + guidegate.VERSION)

    def test_census_drill_matches_live_census(self):
        body = demo_guideproof.run_demo()
        self.assertEqual(body["drills"][7]["census"],
                         guidegate.census())

    def test_amber_drill_stays_amber(self):
        body = demo_guideproof.run_demo()
        self.assertEqual(body["drills"][5]["fate"], "amber")

    def test_payload_digest_stable_across_replays(self):
        a = demo_guideproof.run_demo()
        b = demo_guideproof.run_demo()
        self.assertEqual(a["sha256"], b["sha256"])


if __name__ == "__main__":
    unittest.main()
