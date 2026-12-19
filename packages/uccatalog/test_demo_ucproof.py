"""Tests for the UCProof demo payload."""

import json
import os
import unittest

import demo_ucproof
import lakehouse
import uccatalog


class TestDemoShape(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_ucproof.run_demo()

    def test_demo_version(self):
        self.assertEqual(self.body["demo"], "ucproof-demo@1.0.0")

    def test_drill_count_and_names(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_ucproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severities(self):
        severities = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(severities, ["green", "green", "green",
                                      "green", "green", "amber",
                                      "green", "green"])

    def test_all_drills_green_or_amber(self):
        for drill in self.body["drills"]:
            self.assertIn(drill["fate"], ("green", "amber"))

    def test_amber_is_the_live_catalog(self):
        amber = [d for d in self.body["drills"]
                 if d["fate"] == "amber"]
        self.assertEqual(len(amber), 1)
        self.assertEqual(amber[0]["name"], "live-catalog-unverified")

    def test_mechanism_pins(self):
        m = self.body["mechanism"]
        self.assertEqual(m["name"], "uccatalog-external-catalog-seam")
        self.assertEqual(m["port"], "packages/uccatalog")
        self.assertIn("lakehouse@1.1.0", m["adopted_by"])

    def test_self_integrity_inside_body(self):
        self.assertIn("self_integrity", self.body)
        self.assertEqual(len(self.body["sha256"]), 64)


class TestDrillPins(unittest.TestCase):
    def test_adoption_drill_proves_real_wiring(self):
        manifest = lakehouse.catalog_manifest()
        self.assertEqual(manifest["engine"],
                         "uccatalog:uccatalog@1.0.0")
        self.assertEqual(lakehouse.__version__, "1.1.0")
        self.assertEqual(manifest["commits"], 0)
        self.assertEqual(len(manifest["plans"]), 4)
        self.assertTrue(all(p["draft"] for p in manifest["plans"]))

    def test_census_drill_pins(self):
        drill = [d for d in demo_ucproof.run_demo()["drills"]
                 if d["name"] == "census"][0]
        self.assertEqual(drill["adopters"], ["packages/lakehouse"])
        self.assertEqual(drill["adopted_from_birth"],
                         "wave 54 (ADR-0118)")
        self.assertEqual(len(drill["posture"]), 7)
        self.assertEqual(drill["asset_count"], 4)

    def test_draft_drill_never_commits(self):
        drill = [d for d in demo_ucproof.run_demo()["drills"]
                 if d["name"] == "draft-only-never-commits"][0]
        self.assertIs(drill["plan"]["draft"], True)
        self.assertEqual(drill["plan"]["operation"],
                         "create-if-absent")
        self.assertEqual(len(drill["plan"]["plan_sha256"]), 64)

    def test_verify_drill_names_delta(self):
        drill = [d for d in demo_ucproof.run_demo()["drills"]
                 if d["name"]
                 == "verify-registration-four-eyes-drift-named"][0]
        self.assertEqual(drill["drift"]["delta"]["expected_sha256"],
                         "0" * 64)
        self.assertIs(drill["drift"]["overridden"], False)
        self.assertIs(drill["agree"]["overridden"], False)


class TestFileEmission(unittest.TestCase):
    def test_payload_written_deterministic(self):
        body = demo_ucproof.run_demo()
        expect = json.dumps(body, sort_keys=True,
                            separators=(",", ":"))
        if os.path.exists(demo_ucproof.OUT):
            with open(demo_ucproof.OUT) as fh:
                self.assertEqual(fh.read(), expect)


if __name__ == "__main__":
    unittest.main()
