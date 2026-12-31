"""Tests for the SchemaProof demo payload."""

import json
import os
import unittest

import demo_schemaproof
import schemagate
import datasetforge


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_schemaproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "schemaproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_schemaproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        self.assertEqual([d["severity"] for d in self.body["drills"]],
                         ["green", "green", "green", "green", "green",
                          "amber", "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_crawl(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"], "live-schema-crawl-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"],
                         "schemagate-schema-scan-to-approved-map")
        self.assertEqual(m["port"], "packages/schemagate")
        self.assertIn("datasetforge schema-map-report",
                      m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        rep = datasetforge.schema_map_report()
        self.assertEqual(rep["engine"], "schemagate:schemagate@1.0.0")
        self.assertEqual(rep["commits"], 0)
        self.assertEqual(len(rep["sources"]), 3)

    def test_census_drill_pins(self):
        drill = [d for d in demo_schemaproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/datasetforge"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 66 (ADR-0130)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["source_count"], 3)

    def test_apply_drill_proves_passthrough(self):
        drill = [d for d in demo_schemaproof.run_demo()["drills"]
                 if d["name"]
                 == "apply-maps-only-approved-passthrough-named"][0]
        self.assertEqual(drill["applied"]["passthrough_named"],
                         ["free_text_note"])
        self.assertEqual(drill["applied"]["mapped"]
                         ["diagnosis_code"], "O80")


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_schemaproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        path = os.path.join(os.path.dirname(__file__), "..", "..",
                            "apps", "pwa", "schemaproof.json")
        with open(path) as fh:
            on_disk = fh.read()
        self.assertEqual(on_disk, expect)


if __name__ == "__main__":
    unittest.main()
