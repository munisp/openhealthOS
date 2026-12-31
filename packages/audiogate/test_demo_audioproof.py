"""Tests for the AudioProof demo payload."""

import json
import os
import unittest

import demo_audioproof
import audiogate
import docclean


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_audioproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "audioproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_audioproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_asr(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"], "live-asr-ocr-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"],
                         "audiogate-audio-burned-in-redaction")
        self.assertEqual(m["port"], "packages/audiogate")
        self.assertIn("docclean audio-redaction-report",
                      m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = docclean.audio_redaction_report()
        self.assertEqual(rep["engine"], "audiogate:audiogate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["profiles"]), 3)

    def test_census_drill_pins(self):
        drill = [d for d in demo_audioproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/docclean"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 67 (ADR-0131)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["profile_count"], 3)

    def test_redact_drill_proves_residual_stated(self):
        drill = [d for d in demo_audioproof.run_demo()["drills"]
                 if d["name"]
                 == "redact-mutes-only-approved-residual-named"][0]
        self.assertEqual(drill["redaction"]["redacted_s"], 6.0)
        self.assertIn("residual", drill["redaction"])


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_audioproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        path = os.path.join(os.path.dirname(__file__), "..", "..",
                            "apps", "pwa", "audioproof.json")
        with open(path) as fh:
            on_disk = fh.read()
        self.assertEqual(on_disk, expect)


if __name__ == "__main__":
    unittest.main()
