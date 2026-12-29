"""Tests for tatgate — the diagnostic turnaround-time rail."""

import copy
import unittest

import tatgate


class TestContracts(unittest.TestCase):
    def test_version_stamp(self):
        self.assertEqual(tatgate.__version__, "1.0.0")
        self.assertEqual(tatgate.VERSION, "tatgate@1.0.0")

    def test_contracts_closed_three(self):
        self.assertEqual(sorted(tatgate.TAT_CONTRACTS),
                         ["cxr", "fbc", "hiv-screen"])
        self.assertEqual(len(tatgate.TAT_CONTRACTS), 3)

    def test_every_contract_four_eyes(self):
        for e in tatgate.TAT_CONTRACTS.values():
            self.assertGreaterEqual(len(e["ratified_by"]), 2)

    def test_unknown_refuses_naming_candidates(self):
        with self.assertRaises(tatgate.TATError) as ctx:
            tatgate.get_contract("mri")
        self.assertIn("absence is not a value", str(ctx.exception))
        self.assertIn("fbc", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"mri": {"tat_hours": 2.0, "ratified_by": ("one",)}}
        with self.assertRaises(tatgate.TATError) as ctx:
            tatgate.get_contract("mri", ghost)
        self.assertIn("four eyes", str(ctx.exception))

    def test_self_ratify_refuses(self):
        reg = copy.deepcopy(tatgate.TAT_CONTRACTS)
        p = tatgate.propose_contract(
            "lipid", {"tat_hours": 6.0}, proposer="lab-amina",
            registry=reg)
        self.assertIs(p["draft"], True)
        self.assertNotIn("lipid", reg)
        with self.assertRaises(tatgate.TATError):
            tatgate.ratify_contract(p, ratifier="lab-amina",
                                    registry=reg)
        landed = tatgate.ratify_contract(p, ratifier="qa-tobi",
                                         registry=reg)
        self.assertEqual(landed["ratified_by"],
                         ("lab-amina", "qa-tobi"))


class TestAging(unittest.TestCase):
    def test_within_tat(self):
        a = tatgate.compute_aging("hiv-screen",
                                  {"order": 0.0, "result": 0.5})
        self.assertIs(a["within_tat"], True)
        self.assertIs(a["escalated"], False)
        self.assertEqual(a["current_stage"], "result")

    def test_breach_escalates_naming_delta(self):
        a = tatgate.compute_aging("fbc", {"order": 0.0,
                                          "sample": 1.0,
                                          "result": 6.0})
        self.assertIs(a["within_tat"], False)
        self.assertIs(a["escalated"], True)
        self.assertEqual(a["delta_hours"], 2.0)

    def test_backwards_clock_refuses(self):
        with self.assertRaises(tatgate.TATError) as ctx:
            tatgate.compute_aging("fbc", {"order": 0.0,
                                          "sample": 3.0,
                                          "result": 1.0})
        self.assertIn("never rewritten", str(ctx.exception))

    def test_missing_order_refuses(self):
        with self.assertRaises(tatgate.TATError):
            tatgate.compute_aging("fbc", {"result": 2.0})

    def test_prose_timestamp_refuses(self):
        with self.assertRaises(tatgate.TATError):
            tatgate.compute_aging("fbc", {"order": 0.0,
                                          "result": "soon"})

    def test_deterministic(self):
        a = tatgate.compute_aging("cxr", {"order": 0.0,
                                          "report": 20.0})
        self.assertEqual(a, tatgate.compute_aging(
            "cxr", {"order": 0.0, "report": 20.0}))


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(tatgate.TATError):
            tatgate.verify_aging("fbc", {"order": 0.0, "result": 2.0},
                                 reporter="lab-amina",
                                 auditor="lab-amina")

    def test_never_overridden(self):
        v = tatgate.verify_aging("fbc", {"order": 0.0,
                                         "result": 6.0},
                                 reporter="lab-amina",
                                 auditor="qa-tobi")
        self.assertIs(v["escalated"], True)
        self.assertIs(v["overridden"], False)


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        self.assertEqual(len(tatgate.POSTURE), 7)
        self.assertTrue(all(v is False
                            for v in tatgate.POSTURE.values()))

    def test_census_pins(self):
        c = tatgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["contract_count"], 3)
        self.assertEqual(c["stages"], ["order", "sample", "result",
                                       "report"])
        self.assertEqual(c["adopters"], ["packages/resultloop"])
        self.assertEqual(c["adopted_from_birth"], "wave 56 (ADR-0120)")


if __name__ == "__main__":
    unittest.main()
