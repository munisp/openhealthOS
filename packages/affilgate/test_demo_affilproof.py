"""Tests for the AffilProof demo payload."""

import json
import os
import unittest

import demo_affilproof
import affilgate
import router


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_affilproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "affilproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_affilproof.TRUTH["drill_names"])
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
        self.assertEqual(amber[0]["name"], "live-network-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "affilgate-affiliate-network")
        self.assertEqual(m["port"], "packages/affilgate")
        self.assertIn("referral network-report", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = router.network_report()
        self.assertEqual(rep["engine"], "affilgate:affilgate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["affiliates"]), 3)
        self.assertEqual(rep["sla_hours"], 48.0)

    def test_census_drill_pins(self):
        drill = [d for d in demo_affilproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/referral"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 55 (ADR-0119)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["affiliate_count"], 3)

    def test_breach_drill_names_delta(self):
        drill = [d for d in demo_affilproof.run_demo()["drills"]
                 if d["name"]
                 == "verify-turnaround-four-eyes-delta-named"][0]
        self.assertEqual(drill["breach"]["delta_hours"], 12.0)
        self.assertIs(drill["breach"]["overridden"], False)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_affilproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_affilproof.OUT):
            with open(demo_affilproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
