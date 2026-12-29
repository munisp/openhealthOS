"""Tests for hmogate (ADR-0124)."""

import copy
import unittest

import hmogate


def _plan(desk="desk-nhia-ffs-canned"):
    return hmogate.request_authorization(
        desk, member_id="mem-1", tariff_code="CONS-01",
        est_amount=5000.0)


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(hmogate.AUTH_DESKS),
                         ["desk-hygeia-canned",
                          "desk-nhia-ffs-canned",
                          "desk-reliance-canned"])

    def test_all_ratified(self):
        for entry in hmogate.AUTH_DESKS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.get_desk("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(hmogate.AUTH_DESKS)
        ghost["ghost"] = {"scheme": "G", "tariff_table": "t",
                          "ratified_by": ("one",)}
        with self.assertRaises(hmogate.HmoError):
            hmogate.get_desk("ghost", ghost)


class TestFourEyes(unittest.TestCase):
    def test_propose_draft_never_applies(self):
        reg = copy.deepcopy(hmogate.AUTH_DESKS)
        draft = hmogate.propose_desk(
            "desk-new", {"scheme": "NEW", "tariff_table": "t"},
            proposer="hmo-sade", registry=reg)
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("desk-new", reg)

    def test_duplicate_refuses(self):
        reg = copy.deepcopy(hmogate.AUTH_DESKS)
        with self.assertRaises(hmogate.HmoError):
            hmogate.propose_desk("desk-nhia-ffs-canned",
                                 {"scheme": "X"},
                                 proposer="hmo-sade", registry=reg)

    def test_no_scheme_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.propose_desk("x", {"tariff_table": "t"},
                                 proposer="hmo-sade")

    def test_self_ratify_refuses(self):
        draft = hmogate.propose_desk("x", {"scheme": "X"},
                                     proposer="hmo-sade")
        with self.assertRaises(hmogate.HmoError):
            hmogate.ratify_desk(draft, ratifier="hmo-sade")

    def test_ratify_applies(self):
        reg = {}
        draft = hmogate.propose_desk("x", {"scheme": "X"},
                                     proposer="hmo-sade", registry=reg)
        out = hmogate.ratify_desk(draft, ratifier="hmo-tunde",
                                  registry=reg)
        self.assertEqual(out["status"], "RATIFIED")
        self.assertEqual(len(reg["x"]["ratified_by"]), 2)


class TestAuthorization(unittest.TestCase):
    def test_request_is_draft_pending_never_approved(self):
        plan = _plan()
        self.assertEqual(plan["status"], "DRAFT")
        self.assertEqual(plan["decision"], "PENDING")
        self.assertTrue(plan["auth_code"].startswith("AUTH-"))

    def test_deterministic_auth_code(self):
        self.assertEqual(_plan()["auth_code"], _plan()["auth_code"])

    def test_bad_amount_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.request_authorization(
                "desk-nhia-ffs-canned", member_id="m",
                tariff_code="T", est_amount=True)

    def test_blank_member_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.request_authorization(
                "desk-nhia-ffs-canned", member_id=" ",
                tariff_code="T", est_amount=1.0)


class TestDecision(unittest.TestCase):
    def test_approve_names_human(self):
        out = hmogate.record_decision(_plan(), decision="APPROVED",
                                      by="hmo-amina")
        self.assertEqual(out["status"], "DECIDED")
        self.assertEqual(out["decision"], "APPROVED")

    def test_denial_requires_reason(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.record_decision(_plan(), decision="DENIED",
                                    by="hmo-amina")

    def test_maybe_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.record_decision(_plan(), decision="MAYBE",
                                    by="hmo-amina")

    def test_anonymous_decision_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.record_decision(_plan(), decision="APPROVED",
                                    by=" ")


class TestLinkClaim(unittest.TestCase):
    def test_unlinked_claim_refuses_naming_gap(self):
        plan = hmogate.record_decision(_plan(), decision="APPROVED",
                                       by="hmo-amina")
        with self.assertRaises(hmogate.HmoError) as ctx:
            hmogate.link_claim(plan, {"claim_id": "CLM-9",
                                      "auth_code": "AUTH-GHOST"})
        self.assertIn("unlinked", str(ctx.exception))

    def test_pending_refuses(self):
        with self.assertRaises(hmogate.HmoError) as ctx:
            hmogate.link_claim(_plan(), {"claim_id": "CLM-1",
                                         "auth_code":
                                         _plan()["auth_code"]})
        self.assertIn("PENDING", str(ctx.exception))

    def test_denied_refuses_naming_reason(self):
        plan = hmogate.record_decision(_plan(), decision="DENIED",
                                       by="hmo-amina",
                                       reason="excluded-service")
        with self.assertRaises(hmogate.HmoError) as ctx:
            hmogate.link_claim(plan, {"claim_id": "CLM-1",
                                      "auth_code":
                                      plan["auth_code"]})
        self.assertIn("excluded-service", str(ctx.exception))

    def test_linked(self):
        plan = hmogate.record_decision(_plan(), decision="APPROVED",
                                       by="hmo-amina")
        out = hmogate.link_claim(plan, {"claim_id": "CLM-1",
                                        "auth_code":
                                        plan["auth_code"]})
        self.assertTrue(out["linked"])


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(hmogate.HmoError):
            hmogate.verify_authorization(_plan(), reporter="hmo-sade",
                                         auditor="hmo-sade")

    def test_overridden_never(self):
        out = hmogate.verify_authorization(_plan(),
                                           reporter="hmo-sade",
                                           auditor="hmo-tunde")
        self.assertIs(out["overridden"], False)
        self.assertEqual(out["decision"], "PENDING")


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = hmogate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["desk_count"], 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/nhia"])
        self.assertEqual(c["adopted_from_birth"], "wave 60 (ADR-0124)")


if __name__ == "__main__":
    unittest.main()
