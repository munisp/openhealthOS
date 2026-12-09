"""Demo tests for disclosureproof (ADR-0110)."""
import json
import os
import unittest

import demo_disclosuregate
import disclosuregate
import medgemma


class TestDemoDeterminism(unittest.TestCase):
    def test_run_demo_byte_identical(self):
        a = demo_disclosuregate.run_demo()
        b = demo_disclosuregate.run_demo()
        self.assertEqual(json.dumps(a, sort_keys=True),
                         json.dumps(b, sort_keys=True))

    def test_stamp_matches_body(self):
        import hashlib
        body = demo_disclosuregate.run_demo()
        sha = body.pop("sha256")
        recomputed = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        self.assertEqual(sha, recomputed)


class TestStampContract(unittest.TestCase):
    def test_compact_contract(self):
        body = demo_disclosuregate.run_demo()
        self.assertEqual(body["self_integrity"]["contract"], "compact")
        self.assertEqual(body["demo"], "disclosureproof-demo@1.0.0")


class TestDrillPins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_disclosuregate.run_demo()
        cls.drills = {d["name"]: d for d in cls.body["drills"]}

    def test_drill_names_and_severities(self):
        self.assertEqual(
            [d["name"] for d in self.body["drills"]],
            demo_disclosuregate.TRUTH["drill_names"])
        self.assertEqual(
            [d["severity"] for d in self.body["drills"]],
            ["green", "green", "green", "green", "green",
             "amber", "green", "green"])

    def test_rates_drill(self):
        d = self.drills["rates-are-data-with-status"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["headline_rate"], 0.15)
        self.assertTrue(d["all_statused"])

    def test_undisclosed_drill(self):
        d = self.drills["undisclosed-draft-refuses"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("R4.3", d["refusal"])

    def test_stripped_drill(self):
        d = self.drills["stripped-disclosure-refuses"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("stripped", d["refusal"])

    def test_zero_drill(self):
        d = self.drills["zero-is-never-quoted"]
        self.assertEqual(d["fate"], "green")
        self.assertIn("infallible", d["zero_refusal"])

    def test_graduation_drill(self):
        d = self.drills["graduation-is-four-eyes"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["graduated"]["status"], "estate-measured")

    def test_live_measurement_drill_amber(self):
        d = self.drills["live-measurement-unverified"]
        self.assertEqual(d["fate"], "amber")
        self.assertFalse(d["weights_present"])
        self.assertEqual(d["vendor_stated_rates"], 2)

    def test_adoption_drill(self):
        d = self.drills["adoption-real-medgemma-disclosure-report"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(d["undisclosed"], 0)
        self.assertEqual(d["disclosure_count"], 2)

    def test_census_drill(self):
        d = self.drills["census"]
        self.assertEqual(d["fate"], "green")
        self.assertEqual(len(d["posture"]), 6)


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_adopts(self):
        self.assertEqual(medgemma.__version__, "2.4.0")
        report = medgemma.disclosure_report()
        self.assertEqual(report["undisclosed"], 0)
        census = medgemma.census()
        self.assertEqual(census["disclosure"]["engine"],
                         "disclosuregate")
        self.assertEqual(disclosuregate.census()["adopters"],
                         ["packages/medgemma"])


class TestPayloadWritten(unittest.TestCase):
    def test_out_path(self):
        self.assertTrue(demo_disclosuregate.OUT.endswith(
            os.path.join("apps", "pwa", "disclosureproof.json")))


if __name__ == "__main__":
    unittest.main()
