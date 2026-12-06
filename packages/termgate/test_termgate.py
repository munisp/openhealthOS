"""Tests for the termgate package (ADR-0108)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))

import termgate  # noqa: E402


def _accepted_ledger():
    ledger = {}
    termgate.record_acceptance(
        ledger, "dr-amina", witnessed_by="dr-bello",
        terms_version=termgate.TERMS["version_required"],
        accepted_at="2026-12-04T09:00:00Z")
    return ledger


def _deployment(**over):
    dep = {"name": "synthetic-hospital-edge", "active": True,
           "offline": True, "network_calls": 0,
           "phi_leaves_device": False, "languages": ["en"],
           "tier_model": "medgemma-2-e4b"}
    dep.update(over)
    return dep


class TestTermsAcceptance(unittest.TestCase):
    def test_record_four_eyes(self):
        ledger = _accepted_ledger()
        self.assertIn("dr-amina", ledger)
        self.assertEqual(ledger["dr-amina"]["witnessed_by"], "dr-bello")

    def test_self_witnessed_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.record_acceptance(
                {}, "dr-amina", witnessed_by="dr-amina",
                terms_version=termgate.TERMS["version_required"],
                accepted_at="2026-12-04T09:00:00Z")
        self.assertIn("four-eyes", str(ctx.exception))

    def test_wrong_version_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.record_acceptance(
                {}, "dr-amina", witnessed_by="dr-bello",
                terms_version="hai-def-2025-05",
                accepted_at="2026-12-04T09:00:00Z")
        self.assertIn("older terms", str(ctx.exception))

    def test_empty_fields_refuse(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.record_acceptance(
                {}, "", witnessed_by="dr-bello",
                terms_version=termgate.TERMS["version_required"],
                accepted_at="2026-12-04T09:00:00Z")
        with self.assertRaises(termgate.TermRefusal):
            termgate.record_acceptance(
                {}, "dr-amina", witnessed_by="dr-bello",
                terms_version=termgate.TERMS["version_required"],
                accepted_at="")

    def test_duplicate_refuses(self):
        ledger = _accepted_ledger()
        with self.assertRaises(termgate.TermRefusal):
            termgate.record_acceptance(
                ledger, "dr-amina", witnessed_by="dr-bello",
                terms_version=termgate.TERMS["version_required"],
                accepted_at="2026-12-05T09:00:00Z")

    def test_unrecorded_terms_refuse_serving(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.assert_serving_allowed({})
        self.assertIn("terms unrecorded", str(ctx.exception))


class TestKillSwitch(unittest.TestCase):
    def test_deactivated_deployment_refuses(self):
        dep = termgate.deactivate(
            _deployment(), reason="licensor termination notice",
            by="ops-lead")
        self.assertFalse(dep["active"])
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.serve(dep)
        self.assertIn("licensor termination notice",
                      str(ctx.exception))

    def test_deactivation_without_reason_refuses(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.deactivate(_deployment(), reason=" ", by="ops")

    def test_deletion_procedure_enumerates_and_verifies(self):
        steps = termgate.deletion_procedure()
        self.assertGreaterEqual(len(steps), 4)
        self.assertTrue(any("zero copies remain" in s for s in steps))

    def test_active_deployment_serves(self):
        self.assertTrue(termgate.serve(_deployment()))


class TestOfflinePosture(unittest.TestCase):
    def test_clean_offline_passes(self):
        self.assertTrue(termgate.assert_offline_posture(_deployment()))

    def test_phi_leaving_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.assert_offline_posture(
                _deployment(phi_leaves_device=True))
        self.assertIn("PHI", str(ctx.exception))

    def test_network_call_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.assert_offline_posture(_deployment(network_calls=1))
        self.assertIn("network", str(ctx.exception))

    def test_undeclared_offline_refuses(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.assert_offline_posture(_deployment(offline=False))


class TestLanguageScope(unittest.TestCase):
    def test_tested_language_passes(self):
        out = termgate.check_language_scope(["en"])
        self.assertEqual(out["scope"], "subset")

    def test_untested_language_refuses_naming_it(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.check_language_scope(["en", "yo"])
        self.assertIn("yo", str(ctx.exception))

    def test_empty_scope_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.check_language_scope([])
        self.assertIn("absence is not a language", str(ctx.exception))


class TestImageRegressionGate(unittest.TestCase):
    def test_regressed_modality_without_evidence_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.image_task_gate("chest-xray", "medgemma-2-e4b")
        self.assertIn("regression gate", str(ctx.exception))

    def test_evidence_four_eyes_passes(self):
        out = termgate.image_task_gate(
            "chest-xray", "medgemma-2-e4b",
            evidence={"proposer": "dr-amina", "approver": "dr-bello",
                      "study": "sh-noninferiority-2026-12"})
        self.assertEqual(out["gate"], "passed")

    def test_self_ratified_evidence_refuses(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.image_task_gate(
                "chest-xray", "medgemma-2-e4b",
                evidence={"proposer": "dr-amina", "approver": "dr-amina"})

    def test_unaffected_modality_routes_through(self):
        out = termgate.image_task_gate("fundus", "medgemma-2-e4b")
        self.assertEqual(out["routed_to"], "medgemma-2-e4b")

    def test_regressed_on_retained_tier_routes(self):
        out = termgate.image_task_gate("chest-xray",
                                       "medgemma-1.x-image")
        self.assertEqual(out["routed_to"], "medgemma-1.x-image")


class TestTranscriptionScope(unittest.TestCase):
    def test_live_listening_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.transcribe("live")
        self.assertIn("recordings only", str(ctx.exception))

    def test_recording_accepted(self):
        self.assertFalse(termgate.transcribe("recording")[
            "live_listening"])

    def test_unknown_mode_refuses(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.transcribe("stream")


class TestVendorClaims(unittest.TestCase):
    def test_claims_carry_unverified_status(self):
        for claim in termgate.VENDOR_CLAIMS:
            self.assertEqual(claim["status"], "vendor-claim-unverified")

    def test_cite_as_fact_refuses(self):
        with self.assertRaises(termgate.TermRefusal) as ctx:
            termgate.cite_claim_as_fact("grounded-qa-e4b")
        self.assertIn("independent evaluation", str(ctx.exception))

    def test_unknown_claim_refuses(self):
        with self.assertRaises(termgate.TermRefusal):
            termgate.report_claim("made-up-claim")


class TestDeploymentReport(unittest.TestCase):
    def test_report_computed(self):
        report = termgate.deployment_report(
            _accepted_ledger(), _deployment())
        self.assertTrue(report["terms_accepted"])
        self.assertEqual(report["kill_switch"], "armed")
        self.assertEqual(report["notice"], termgate.NOTICE)
        self.assertEqual(report["vendor_claims_unverified"], 4)

    def test_deactivated_refuses_report(self):
        dep = termgate.deactivate(_deployment(), reason="x", by="ops")
        with self.assertRaises(termgate.TermRefusal):
            termgate.deployment_report(_accepted_ledger(), dep)


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        posture = termgate.census()["posture"]
        self.assertEqual(len(posture), 8)
        self.assertTrue(all(v is False for v in posture.values()))

    def test_adopters_and_scope(self):
        c = termgate.census()
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertEqual(c["adopted_from_birth"], "wave 44 (ADR-0108)")
        self.assertIn("medgemma", c["adoption_scope"])

    def test_census_fixture_data(self):
        c = termgate.census()
        self.assertEqual(c["safety_tested_languages"], ["en"])
        self.assertEqual(c["retained_image_tier"],
                         "medgemma-1.x-image")
        self.assertEqual(c["vendor_claims"], 4)


if __name__ == "__main__":
    unittest.main()
