"""SigLipProof demo tests (ADR-0113)."""

from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medsiglip"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "imgfinding"))

import demo_medsiglip as demo  # noqa: E402
import medsiglip  # noqa: E402
import imgfinding  # noqa: E402


class TestBodyShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "siglipproof-demo@1.0.0")

    def test_drill_count_and_truth_alignment(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo.TRUTH["drill_names"])
        severities = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(severities, demo.TRUTH["severities"])

    def test_severity_pattern(self):
        severities = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(severities, ["green", "green", "green", "green",
                                      "green", "amber", "green", "green"])

    def test_self_integrity_compact(self):
        self.assertEqual(self.body["self_integrity"]["contract"],
                         "compact")
        body = dict(self.body)
        self.assertEqual(len(body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo.run_demo()

    def test_licence_drill(self):
        drill = self.body["drills"][0]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["licence"], "HAI-DEF")
        self.assertTrue(drill["weights_released"])
        self.assertFalse(drill["vendored"])
        self.assertEqual(drill["refused_dependencies"],
                         ["torch", "transformers"])

    def test_confidence_drill(self):
        drill = self.body["drills"][1]
        self.assertEqual(drill["severity"], "green")
        self.assertIn("never calibrated confidence",
                      drill["confidence_refusal"])

    def test_threshold_drill(self):
        drill = self.body["drills"][2]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["screen_threshold"],
                         medsiglip.SCREEN_THRESHOLD)
        self.assertEqual(len(drill["refusals"]), 4)
        self.assertTrue(all(drill["refusals"]))

    def test_verdict_drill_computed(self):
        drill = self.body["drills"][3]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["verdict"], "positive")
        self.assertEqual(drill["label"], "consolidation")
        self.assertEqual(drill["similarity"], 0.62)
        self.assertEqual(drill["threshold"], medsiglip.SCREEN_THRESHOLD)

    def test_ablation_drill(self):
        drill = self.body["drills"][4]
        self.assertEqual(drill["severity"], "green")
        self.assertEqual(drill["ablation"]["image_only"], 0.479)
        self.assertEqual(drill["ablation"]["text_only"], 0.746)
        self.assertEqual(drill["ablation"]["multimodal"], 0.738)
        self.assertEqual(drill["ablation"]["status"],
                         "vendor-claim-unverified")

    def test_live_drill_stated_amber(self):
        drill = self.body["drills"][5]
        self.assertEqual(drill["severity"], "amber")
        self.assertIn("weights absent", drill["refusal"])
        self.assertFalse(drill["weights_present"])

    def test_adoption_drill_proves_real_wiring(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["severity"], "green")
        report = drill["report"]
        self.assertEqual(report["engine_version"], medsiglip.__version__)
        self.assertEqual(report["screen_count"], 2)
        self.assertEqual(report["positive_count"], 1)
        self.assertEqual(report["findings_minted"], 0)
        positive = [s for s in report["screens"]
                    if s["verdict"] == "positive"]
        self.assertEqual(positive[0]["label"], "consolidation")

    def test_adoption_byte_identical_to_direct_recompute(self):
        drill = self.body["drills"][6]
        self.assertEqual(drill["report"], imgfinding.prescreen_report())

    def test_census_drill(self):
        drill = self.body["drills"][7]
        self.assertEqual(drill["adapter"], "stdlib-canned")
        self.assertEqual(len(drill["posture"]), 9)
        self.assertTrue(all(v is False for v in drill["posture"].values()))
        self.assertEqual(drill["adopters"], ["packages/imgfinding"])
        self.assertEqual(drill["adopted_from_birth"], "wave 49 (ADR-0113)")
        self.assertEqual(drill["screen_threshold"],
                         medsiglip.SCREEN_THRESHOLD)


class TestAdoptionReal(unittest.TestCase):
    def test_imgfinding_version_bumped(self):
        self.assertEqual(imgfinding.__version__, "1.1.0")

    def test_imgfinding_prescreen_uses_medsiglip(self):
        report = imgfinding.prescreen_report()
        self.assertEqual(report["engine"], "medsiglip")
        self.assertEqual(report["engine_version"], "1.0.0")
        self.assertEqual(report["engine_version"], medsiglip.__version__)

    def test_imgfinding_census_prescreen_block(self):
        c = imgfinding.census()
        self.assertEqual(c["version"], "imgfinding@1.1.0")
        self.assertEqual(c["prescreen"]["engine"], "medsiglip")
        self.assertEqual(c["prescreen"]["engine_version"],
                         medsiglip.__version__)
        for value in c["prescreen"]["posture"].values():
            self.assertFalse(value)

    def test_medsiglip_adoption_pins(self):
        c = medsiglip.census()
        self.assertEqual(c["adopters"], ["packages/imgfinding"])
        self.assertEqual(c["adopted_from_birth"], "wave 49 (ADR-0113)")


class TestPayloadOnDisk(unittest.TestCase):
    def test_payload_matches_demo(self):
        demo.main()
        with open(demo.OUT, "r", encoding="utf-8") as fh:
            on_disk = json.load(fh)
        self.assertEqual(on_disk["demo"], "siglipproof-demo@1.0.0")
        self.assertEqual(on_disk, demo.run_demo())


if __name__ == "__main__":
    unittest.main()
