"""Demo tests for deviceproof (ADR-0109)."""
import json
import os
import unittest

import demo_devicegate
import devicegate
import medgemma


class TestDemoDeterminism(unittest.TestCase):
    def test_run_demo_byte_identical(self):
        a = demo_devicegate.run_demo()
        b = demo_devicegate.run_demo()
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_stamp_matches_body(self):
        import hashlib
        body = demo_devicegate.run_demo()
        sha = body.pop("sha256")
        recomputed = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, recomputed)


class TestStampContract(unittest.TestCase):
    def test_compact_contract(self):
        body = demo_devicegate.run_demo()
        self.assertEqual(body["self_integrity"]["contract"], "compact")
        self.assertEqual(body["demo"], "deviceproof-demo@1.0.0")


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_devicegate.run_demo()
        cls.drills = {d["name"]: d for d in cls.body["drills"]}

    def test_drill_names_and_severities(self):
        self.assertEqual(
            [d["name"] for d in self.body["drills"]],
            demo_devicegate.TRUTH["drill_names"])
        self.assertEqual(
            [d["severity"] for d in self.body["drills"]],
            ["green", "green", "green", "green", "green",
             "amber", "green", "green"])

    def test_floors_drill(self):
        d = self.drills["floors-are-data"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["mobile_floor"]["min_ram_gb"], 12)

    def test_registration_drill(self):
        d = self.drills["device-registration-is-four-eyes"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["registered"]["witnessed_by"], "dr-bello")

    def test_below_floor_drill(self):
        d = self.drills["below-floor-refuses-naming-shortfall"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("8GB < floor 12GB", d["shortfall_refusal"])

    def test_unprofiled_drill(self):
        d = self.drills[
            "unprofiled-device-refuses-naming-candidates"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("edge-tablet-12gb", d["refusal"])

    def test_cloud_fallback_drill(self):
        d = self.drills["cloud-fallback-refuses"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("PHI", d["cloud_refusal"])

    def test_spec_sheet_drill_amber(self):
        d = self.drills["spec-sheet-is-not-a-benchmark"]
        self.assertEqual(d["fate"], "amber")
        self.assertTrue(d["all_unverified"])
        self.assertFalse(d["weights_present"])

    def test_adoption_drill(self):
        d = self.drills["adoption-real-medgemma-device-report"]
        self.assertEqual(d["fate"], "green")
        self.assertTrue(d["admitted"])
        self.assertEqual(d["fallback"]["fallback"], "refuse")

    def test_census_drill(self):
        d = self.drills["census"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(len(d["posture"]), 6)


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_adopts(self):
        self.assertEqual(medgemma.__version__, "2.2.0")
        report = medgemma.device_report()
        self.assertTrue(report["admitted"])
        census = medgemma.census()
        self.assertEqual(census["device"]["engine"], "devicegate")
        self.assertEqual(devicegate.census()["adopters"],
                         ["packages/medgemma"])


class TestPayloadWritten(unittest.TestCase):
    def test_out_path(self):
        self.assertTrue(demo_devicegate.OUT.endswith(
            os.path.join("apps", "pwa", "deviceproof.json")))


if __name__ == "__main__":
    unittest.main()
