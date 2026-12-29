"""Tests for affilgate — the affiliate diagnostics network rail."""

import copy
import unittest

import affilgate


class TestRegistry(unittest.TestCase):
    def test_version_stamp(self):
        self.assertEqual(affilgate.__version__, "1.0.0")
        self.assertEqual(affilgate.VERSION, "affilgate@1.0.0")

    def test_registry_closed_three(self):
        self.assertEqual(sorted(affilgate.AFFILIATES),
                         ["aff-ayetoro-clinic",
                          "aff-moniya-health-post",
                          "aff-oluyole-diagnostics"])
        self.assertEqual(len(affilgate.AFFILIATES), 3)

    def test_every_entry_four_eyes(self):
        for entry in affilgate.AFFILIATES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses_naming_candidates(self):
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.get_affiliate("aff-ghost")
        self.assertIn("absence is not a value", str(ctx.exception))
        self.assertIn("aff-moniya-health-post", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(affilgate.AFFILIATES)
        ghost["aff-ghost"] = {"name": "g", "level": "spoke",
                              "lga": "x", "state": "y",
                              "services": [], "ratified_by": ("one",)}
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.get_affiliate("aff-ghost", ghost)
        self.assertIn("four eyes", str(ctx.exception))

    def test_bool_and_empty_refuse(self):
        for bad in (True, "", "   ", 42):
            with self.assertRaises(affilgate.AffilError):
                affilgate.assert_affiliate(bad)


class TestProposalRatification(unittest.TestCase):
    def setUp(self):
        self.registry = copy.deepcopy(affilgate.AFFILIATES)
        self.proposal = affilgate.propose_affiliate(
            "aff-sango-lab",
            {"name": "Sango Sample Lab", "level": "spoke",
             "lga": "Ibadan North", "state": "Oyo",
             "services": ["sample-collection"]},
            proposer="net-amina", registry=self.registry)

    def test_proposal_draft_never_applies(self):
        self.assertIs(self.proposal["draft"], True)
        self.assertIs(self.proposal["applies"], False)
        self.assertNotIn("aff-sango-lab", self.registry)

    def test_duplicate_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.propose_affiliate(
                "aff-ayetoro-clinic",
                {"name": "x", "level": "spoke", "lga": "a",
                 "state": "b", "services": []},
                proposer="net-amina", registry=self.registry)

    def test_missing_fields_refuse(self):
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.propose_affiliate("aff-x", {"name": "x"},
                                        proposer="net-amina",
                                        registry=self.registry)
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_bad_level_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.propose_affiliate(
                "aff-x",
                {"name": "x", "level": "middle", "lga": "a",
                 "state": "b", "services": []},
                proposer="net-amina", registry=self.registry)

    def test_self_ratify_refuses(self):
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.ratify_affiliate(self.proposal,
                                       ratifier="net-amina",
                                       registry=self.registry)
        self.assertIn("four eyes", str(ctx.exception))

    def test_ratify_lands(self):
        landed = affilgate.ratify_affiliate(self.proposal,
                                            ratifier="ops-tobi",
                                            registry=self.registry)
        self.assertEqual(landed["ratified_by"],
                         ("net-amina", "ops-tobi"))
        self.assertIn("aff-sango-lab", self.registry)


class TestReferral(unittest.TestCase):
    def test_spoke_to_spoke_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.register_referral("aff-ayetoro-clinic",
                                        "aff-moniya-health-post")

    def test_hub_as_spoke_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.register_referral("aff-oluyole-diagnostics",
                                        "aff-oluyole-diagnostics")

    def test_commit_refuses(self):
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.register_referral(
                "aff-ayetoro-clinic", "aff-oluyole-diagnostics",
                commit=True)
        self.assertIn("DRAFT", str(ctx.exception))

    def test_live_adapter_stated_refusal(self):
        with self.assertRaises(affilgate.AffilError) as ctx:
            affilgate.register_referral(
                "aff-ayetoro-clinic", "aff-oluyole-diagnostics",
                adapter=affilgate.ADAPTER_LIVE)
        self.assertIn("live-network-unverified", str(ctx.exception))

    def test_canned_plan_deterministic_draft(self):
        a = affilgate.register_referral("aff-ayetoro-clinic",
                                        "aff-oluyole-diagnostics")
        b = affilgate.register_referral("aff-ayetoro-clinic",
                                        "aff-oluyole-diagnostics")
        self.assertEqual(a, b)
        self.assertIs(a["draft"], True)
        self.assertEqual(a["sla_hours"], 48.0)
        self.assertEqual(len(a["plan_sha256"]), 64)


class TestTurnaround(unittest.TestCase):
    def setUp(self):
        self.plan = affilgate.register_referral(
            "aff-moniya-health-post", "aff-oluyole-diagnostics")

    def test_within_sla_recorded(self):
        v = affilgate.verify_turnaround(
            self.plan, 24.0, reporter="net-amina", auditor="ops-tobi")
        self.assertIs(v["within_sla"], True)
        self.assertIs(v["escalated"], False)
        self.assertIs(v["overridden"], False)
        self.assertEqual(v["delta_hours"], 0.0)

    def test_breach_escalates_naming_delta(self):
        v = affilgate.verify_turnaround(
            self.plan, 60.0, reporter="net-amina", auditor="ops-tobi")
        self.assertIs(v["within_sla"], False)
        self.assertIs(v["escalated"], True)
        self.assertEqual(v["delta_hours"], 12.0)
        self.assertIs(v["overridden"], False)

    def test_self_audit_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.verify_turnaround(
                self.plan, 24.0, reporter="net-amina",
                auditor="net-amina")

    def test_missing_elapsed_refuses(self):
        with self.assertRaises(affilgate.AffilError):
            affilgate.verify_turnaround(
                self.plan, 0, reporter="net-amina", auditor="ops-tobi")


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        self.assertEqual(len(affilgate.POSTURE), 7)
        self.assertTrue(all(v is False
                            for v in affilgate.POSTURE.values()))

    def test_census_pins(self):
        c = affilgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["affiliate_count"], 3)
        self.assertEqual(c["hubs"], ["aff-oluyole-diagnostics"])
        self.assertEqual(len(c["spokes"]), 2)
        self.assertEqual(c["sla_hours"], 48.0)
        self.assertEqual(c["live_status"], "live-network-unverified")
        self.assertEqual(c["adopters"], ["packages/referral"])
        self.assertEqual(c["adopted_from_birth"], "wave 55 (ADR-0119)")
        self.assertEqual(len(c["posture"]), 7)


if __name__ == "__main__":
    unittest.main()
