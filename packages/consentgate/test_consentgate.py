"""Tests for consentgate — patient-consent directive rail
(ADR-0132)."""

import unittest

import consentgate
from consentgate import ConsentError


def _grant():
    p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                  granted_day=10, expires_day=375)
    return consentgate.ratify_grant(p, grantor="con-amina",
                                    witness="con-tunde")


class TestRegistry(unittest.TestCase):
    def test_purposes_are_closed_data(self):
        self.assertEqual(sorted(consentgate.PURPOSES),
                         ["ai-training", "referral-sharing",
                          "research-cohort", "teleconsultation",
                          "treatment"])

    def test_unknown_purpose_refuses_naming_candidates(self):
        with self.assertRaises(ConsentError) as ctx:
            consentgate.get_purpose("marketing")
        self.assertIn("treatment", str(ctx.exception))

    def test_bool_and_prose_refuse(self):
        for bad in (True, "", "   "):
            with self.assertRaises(ConsentError):
                consentgate.get_purpose(bad)

    def test_unratified_refuses_four_eyes(self):
        reg = {"x": {"name": "x", "ratified_by": ("one",)}}
        with self.assertRaises(ConsentError) as ctx:
            consentgate.get_purpose("x", registry=reg)
        self.assertIn("four eyes", str(ctx.exception))


class TestPropose(unittest.TestCase):
    def test_grant_is_draft_never_applies(self):
        p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                      granted_day=10,
                                      expires_day=375)
        self.assertEqual(p["status"], "DRAFT")
        self.assertIs(p["applied"], False)

    def test_backdated_grant_refuses_naming_days(self):
        with self.assertRaises(ConsentError) as ctx:
            consentgate.propose_grant("PSE-7f3a", "treatment",
                                      granted_day=375,
                                      expires_day=10)
        self.assertIn("backdates", str(ctx.exception))

    def test_unknown_purpose_refuses(self):
        with self.assertRaises(ConsentError):
            consentgate.propose_grant("PSE-7f3a", "marketing",
                                      granted_day=10,
                                      expires_day=375)

    def test_prose_days_refuse(self):
        with self.assertRaises(ConsentError):
            consentgate.propose_grant("PSE-7f3a", "treatment",
                                      granted_day="day ten",
                                      expires_day=375)

    def test_empty_patient_key_refuses(self):
        with self.assertRaises(ConsentError):
            consentgate.propose_grant("  ", "treatment",
                                      granted_day=10,
                                      expires_day=375)


class TestRatify(unittest.TestCase):
    def _proposal(self):
        return consentgate.propose_grant("PSE-7f3a", "treatment",
                                         granted_day=10,
                                         expires_day=375)

    def test_self_witness_refuses_four_eyes(self):
        with self.assertRaises(ConsentError) as ctx:
            consentgate.ratify_grant(self._proposal(),
                                     grantor="con-amina",
                                     witness="con-amina")
        self.assertIn("four eyes", str(ctx.exception))

    def test_unnamed_humans_refuse(self):
        with self.assertRaises(ConsentError):
            consentgate.ratify_grant(self._proposal(),
                                     grantor="", witness="con-tunde")

    def test_ratified_is_active_and_applied(self):
        d = _grant()
        self.assertEqual(d["status"], "ACTIVE")
        self.assertIs(d["applied"], True)
        self.assertEqual(d["witness"], "con-tunde")

    def test_draft_required(self):
        with self.assertRaises(ConsentError):
            consentgate.ratify_grant({"status": "ACTIVE"},
                                     grantor="con-amina",
                                     witness="con-tunde")


class TestVerify(unittest.TestCase):
    def test_valid_grant_consents(self):
        v = consentgate.verify_consent(_grant(), purpose="treatment",
                                       day=100)
        self.assertIs(v["consented"], True)
        self.assertEqual(v["grantor"], "con-amina")

    def test_wrong_purpose_is_not_consent_named(self):
        v = consentgate.verify_consent(
            _grant(), purpose="research-cohort", day=100)
        self.assertIs(v["consented"], False)
        self.assertIn("never inferred", v["reason"])

    def test_expired_names_days_over(self):
        v = consentgate.verify_consent(_grant(), purpose="treatment",
                                       day=400)
        self.assertIs(v["consented"], False)
        self.assertIn("25", v["reason"])

    def test_revoked_names_revocation(self):
        d = consentgate.revoke_directive(
            _grant(), by="con-sade", witness="con-funke")
        v = consentgate.verify_consent(d, purpose="treatment",
                                       day=100)
        self.assertIs(v["consented"], False)
        self.assertIn("con-sade", v["reason"])

    def test_draft_is_not_consent(self):
        p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                      granted_day=10,
                                      expires_day=375)
        v = consentgate.verify_consent(p, purpose="treatment",
                                       day=100)
        self.assertIs(v["consented"], False)
        self.assertIn("absence is not consent", v["reason"])

    def test_absent_directive_refuses(self):
        with self.assertRaises(ConsentError):
            consentgate.verify_consent(None, purpose="treatment",
                                       day=100)

    def test_backwards_day_refuses(self):
        with self.assertRaises(ConsentError):
            consentgate.verify_consent(_grant(), purpose="treatment",
                                       day=5)


class TestRevoke(unittest.TestCase):
    def test_double_revoke_refuses_naming_record(self):
        d = consentgate.revoke_directive(
            _grant(), by="con-sade", witness="con-funke")
        with self.assertRaises(ConsentError) as ctx:
            consentgate.revoke_directive(d, by="con-sade",
                                         witness="con-funke")
        self.assertIn("ALREADY revoked", str(ctx.exception))

    def test_self_witness_revoke_refuses(self):
        with self.assertRaises(ConsentError):
            consentgate.revoke_directive(_grant(), by="con-sade",
                                         witness="con-sade")

    def test_draft_revoke_refuses(self):
        p = consentgate.propose_grant("PSE-7f3a", "treatment",
                                      granted_day=10,
                                      expires_day=375)
        with self.assertRaises(ConsentError):
            consentgate.revoke_directive(p, by="con-sade",
                                         witness="con-funke")


class TestFourEyes(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(ConsentError) as ctx:
            consentgate.verify_directive_set(
                [_grant()], reporter="con-amina",
                auditor="con-amina")
        self.assertIn("four eyes", str(ctx.exception))

    def test_overridden_always_false(self):
        d = consentgate.revoke_directive(
            _grant(), by="con-sade", witness="con-funke")
        v = consentgate.verify_directive_set(
            [_grant(), d], reporter="con-amina",
            auditor="con-tunde")
        self.assertIs(v["overridden"], False)
        self.assertEqual(v["active"], 1)
        self.assertEqual(v["revoked"], 1)


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = consentgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["purpose_count"], 5)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False
                            for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/appmarket"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 68 (ADR-0132)")


if __name__ == "__main__":
    unittest.main()
