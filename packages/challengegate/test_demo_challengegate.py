"""Tests for the challengeproof demo (ADR-0112)."""

import json
import os
import unittest

import demo_challengegate as demo


class TestDemoPayload(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = demo.run_demo()

    def test_version_and_clock(self):
        self.assertEqual(self.payload["demo"], "challengeproof-demo@1.0.0")
        self.assertEqual(self.payload["generated_at"],
                         "2026-12-06T00:00:00Z")

    def test_eight_drills_truth_order(self):
        self.assertEqual(
            [d["name"] for d in self.payload["drills"]],
            demo.TRUTH["drill_names"])
        self.assertEqual(
            [d["severity"] for d in self.payload["drills"]],
            demo.TRUTH["severities"])

    def test_severities_one_amber(self):
        sev = [d["severity"] for d in self.payload["drills"]]
        self.assertEqual(sev.count("amber"), 1)
        self.assertEqual(sev.count("green"), 7)

    def test_all_green_fates_except_amber(self):
        for d in self.payload["drills"]:
            if d["name"] == "live-attack-unverified":
                self.assertEqual(d["fate"], "amber")
            else:
                self.assertEqual(d["fate"], "green")

    def test_mechanism(self):
        m = self.payload["mechanism"]
        self.assertEqual(
            m["name"], "challengegate-adversarial-stability-rail")
        self.assertEqual(m["port"], "packages/challengegate")
        self.assertIn("medgemma@2.3.0", m["adopted_by"])

    def test_sha256_self_integrity(self):
        import hashlib
        body = dict(self.payload)
        sha = body.pop("sha256")
        expect = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        self.assertEqual(sha, expect)
        self.assertEqual(
            self.payload["self_integrity"], {"contract": "compact"})

    def test_doctrine_seven_lines(self):
        self.assertEqual(len(self.payload["doctrine"]), 7)


class TestDrillEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.drills = {d["name"]: d for d in demo.run_demo()["drills"]}

    def test_attacks_closed(self):
        d = self.drills["attacks-are-closed-data"]
        self.assertEqual(d["attack_ids"],
                         ["entity-removal", "confounder-injection",
                          "severity-flip"])
        self.assertIn("style-drift", d["unknown_refusal"])

    def test_unchallenged_refusal(self):
        d = self.drills["unchallenged-draft-refuses"]
        self.assertTrue(d["challenged_passes"])
        self.assertIn("unchallenged draft", d["refusal"])
        self.assertIn("ADR-0112", d["refusal"])

    def test_below_floor_escalates(self):
        d = self.drills["stability-below-floor-escalates"]
        self.assertEqual(d["stability"], round(1 / 3, 4))
        self.assertEqual(d["broken_by"], ["confounder-injection",
                                          "entity-removal"])

    def test_floor_data(self):
        d = self.drills["floor-is-data-never-hardcoded"]
        self.assertEqual(d["floor"], 0.5)
        self.assertEqual(len(d["refusals"]), 3)

    def test_escalation_rate(self):
        d = self.drills["escalation-rate-is-a-feature"]
        self.assertEqual(d["escalation_rate"], 0.5)
        self.assertEqual(d["auto_approved"], 1)
        self.assertEqual(d["escalated"], 1)

    def test_live_amber(self):
        d = self.drills["live-attack-unverified"]
        self.assertEqual(d["fate"], "amber")
        self.assertFalse(d["weights_present"])


class TestAdoptionReal(unittest.TestCase):
    def test_medgemma_challenge_report_computed_through_gate(self):
        import challengegate
        import medgemma
        report = medgemma.challenge_report()
        direct = challengegate.stability_report(
            [dict(d) for d in medgemma.CHALLENGE_FIXTURE["drafts"]])
        self.assertEqual(report, direct)
        self.assertEqual(report["draft_count"], 2)
        self.assertEqual(report["escalated"], 1)
        self.assertEqual(report["escalation_rate"], 0.5)

    def test_medgemma_version_pin(self):
        import medgemma
        self.assertEqual(medgemma.__version__, "2.3.0")

    def test_medgemma_census_challenge_block(self):
        import medgemma
        c = medgemma.census()
        self.assertEqual(c["challenge"]["engine"], "challengegate")
        self.assertEqual(c["challenge"]["adopted_from_birth"],
                         "wave 48 (ADR-0112)")


class TestCensusDrill(unittest.TestCase):
    def test_census_contents(self):
        d = {x["name"]: x for x in demo.run_demo()["drills"]}["census"]
        self.assertEqual(d["adapter"], "stdlib-exact")
        self.assertEqual(d["perturbations"], 3)
        self.assertEqual(d["stability_floor"], 0.5)
        self.assertEqual(d["adopters"], ["packages/medgemma"])
        self.assertEqual(d["adopted_from_birth"], "wave 48 (ADR-0112)")
        self.assertTrue(all(v is False for v in d["posture"].values()))


class TestOutputFile(unittest.TestCase):
    def test_main_writes_payload(self):
        demo.main()
        self.assertTrue(os.path.exists(demo.OUT))
        with open(demo.OUT) as fh:
            written = json.load(fh)
        self.assertEqual(written, demo.run_demo())


if __name__ == "__main__":
    unittest.main()
