import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "aigov"))

import demo_adaptgate  # noqa: E402
import adaptgate  # noqa: E402
import aigov  # noqa: E402


class TestDemoPCCPProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_adaptgate.run_demo()

    def test_drill_count_and_order(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_adaptgate.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severity_vector(self):
        sev = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(sev, demo_adaptgate.TRUTH["severities"])
        self.assertEqual(sev.count("green"), 7)
        self.assertEqual(sev.count("amber"), 1)

    def test_fates_match_severities(self):
        for d in self.body["drills"]:
            self.assertEqual(d["fate"], d["severity"])
            self.assertIn(d["fate"], ("green", "amber"))

    def test_determinism(self):
        again = demo_adaptgate.run_demo()
        self.assertEqual(again, self.body)
        self.assertEqual(again["sha256"], self.body["sha256"])

    def test_self_integrity_inside_hashed_body(self):
        body = dict(self.body)
        sha = body.pop("sha256")
        recomputed = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"))
            .encode()).hexdigest()
        self.assertEqual(sha, recomputed)
        self.assertEqual(body["self_integrity"], {"contract": "compact"})

    def test_registry_drill(self):
        d = self.body["drills"][0]
        self.assertEqual(d["versions"],
                         {"medgemma": "2.4.0", "medsiglip": "1.0.0",
                          "mjepa": "1.1.0"})
        self.assertIn("absence is not a value", d["refusal"])

    def test_verification_drill(self):
        d = self.body["drills"][1]
        self.assertTrue(d["verification"]["all_match"])
        self.assertEqual(d["verification"]["adapter_count"], 3)

    def test_pccp_drills(self):
        allowed = self.body["drills"][2]
        self.assertEqual(allowed["wave_bound"],
                         ["label-set-add", "modality-add", "tier-add",
                          "version-bump"])
        prohibited = self.body["drills"][3]
        self.assertEqual(len(prohibited["refusals"]), 7)
        self.assertTrue(all(prohibited["refusals"].values()))

    def test_change_never_auto_applies_drill(self):
        d = self.body["drills"][4]
        self.assertEqual(d["draft"]["status"], "draft-never-applies")
        self.assertEqual(d["apply_refusal"], adaptgate.APPLY_REFUSAL)

    def test_live_adapters_amber(self):
        d = self.body["drills"][5]
        self.assertEqual(d["severity"], "amber")
        self.assertFalse(d["weights_present_any"])
        self.assertEqual(sorted(d["per_adapter"]),
                         ["medgemma", "medsiglip", "mjepa"])

    def test_adoption_drill(self):
        d = self.body["drills"][6]
        self.assertEqual(d["aigov_version"], "1.1.0")
        self.assertEqual(d["governed_adapters"],
                         ["medgemma", "medsiglip", "mjepa"])
        self.assertEqual(d["draft"]["status"], "draft-never-applies")

    def test_census_drill(self):
        d = self.body["drills"][7]
        self.assertEqual(d["adopters"], ["packages/aigov"])
        self.assertEqual(d["adopted_from_birth"], "wave 50 (ADR-0114)")
        self.assertEqual(d["scope"], adaptgate.REGISTRY_SCOPE)
        self.assertEqual(d["licences"], ["HAI-DEF", "MIT"])

    def test_mechanism_and_doctrine(self):
        self.assertEqual(self.body["mechanism"]["name"],
                         "adapter-registry-pccp-gate")
        self.assertEqual(self.body["demo"], "pccpproof-demo@1.0.0")
        self.assertEqual(self.body["generated_at"],
                         "2026-12-10T00:00:00Z")
        self.assertEqual(len(self.body["doctrine"]), 6)


if __name__ == "__main__":
    unittest.main()
