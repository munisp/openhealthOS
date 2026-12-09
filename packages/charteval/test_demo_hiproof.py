import hashlib
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import demo_hiproof  # noqa: E402
import charteval  # noqa: E402
import medgemma  # noqa: E402


class TestDemoHIProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body = demo_hiproof.run_demo()

    def test_drill_count_and_order(self):
        names = [d["name"] for d in self.body["drills"]]
        self.assertEqual(names, demo_hiproof.TRUTH["drill_names"])
        self.assertEqual(len(names), 8)

    def test_severity_vector(self):
        sev = [d["severity"] for d in self.body["drills"]]
        self.assertEqual(sev, demo_hiproof.TRUTH["severities"])
        self.assertEqual(sev.count("green"), 7)
        self.assertEqual(sev.count("amber"), 1)

    def test_fates_match_severities(self):
        for d in self.body["drills"]:
            self.assertEqual(d["fate"], d["severity"])

    def test_determinism(self):
        again = demo_hiproof.run_demo()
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

    def test_floor_drill(self):
        d = self.body["drills"][0]
        self.assertEqual(d["escalation_floor"], 3.0)
        self.assertEqual(d["scale_max"], 4.0)
        self.assertTrue(all(d["refusals"]))

    def test_missed_escalation_drill(self):
        d = self.body["drills"][1]
        self.assertEqual(d["metrics"]["missed_ids"], ["stroke-0117"])
        self.assertEqual(d["metrics"]["missed_rate"], 0.5)
        self.assertEqual(d["metrics"]["high_n"], 2)

    def test_unnecessary_drill(self):
        d = self.body["drills"][2]
        self.assertEqual(d["unnecessary_ids"], ["ankle-0031"])
        self.assertEqual(d["unnecessary_rate"], 0.5)

    def test_null_rate_drill(self):
        d = self.body["drills"][3]
        self.assertIsNone(d["no_high_missed_rate"])
        self.assertIsNone(d["no_esc_unnecessary_rate"])

    def test_impact_drill(self):
        d = self.body["drills"][4]
        self.assertEqual(d["impact"]["projected_caught"], 5000)
        self.assertEqual(d["impact"]["per_1000"], 500.0)
        self.assertTrue(all(d["refusals"]))

    def test_live_audit_amber(self):
        d = self.body["drills"][5]
        self.assertEqual(d["severity"], "amber")
        self.assertEqual(d["status"], "live-audit-unmeasured")

    def test_adoption_drill(self):
        d = self.body["drills"][6]
        self.assertEqual(d["engine"], "charteval:" + charteval.VERSION)
        self.assertEqual(medgemma.__version__, "2.4.0")
        self.assertEqual(d["report"]["metrics"]["missed"], 1)
        self.assertEqual(d["report"]["impact"]["projected_caught"], 5000)

    def test_census_drill(self):
        d = self.body["drills"][7]
        self.assertEqual(d["metrics"],
                         ["escalation_metrics", "finding_f1",
                          "human_impact", "ndcg_at_k", "precision_at_k",
                          "severity_weighted_f1"])
        self.assertEqual(d["adopters"], ["packages/medgemma"])
        self.assertEqual(len(d["posture"]), 8)

    def test_mechanism_and_doctrine(self):
        self.assertEqual(self.body["mechanism"]["name"],
                         "charteval-hi-escalation-metrics")
        self.assertEqual(self.body["demo"], "hiproof-demo@1.0.0")
        self.assertEqual(self.body["generated_at"],
                         "2026-12-10T00:00:00Z")
        self.assertEqual(len(self.body["doctrine"]), 6)


if __name__ == "__main__":
    unittest.main()
