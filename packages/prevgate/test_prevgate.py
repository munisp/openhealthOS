"""Tests for prevgate (ADR-0122)."""

import copy
import unittest

import prevgate


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(prevgate.SCREENING_SCHEDULES),
                         ["bp-screen", "cervical-screen",
                          "diabetes-screen"])

    def test_all_ratified(self):
        for entry in prevgate.SCREENING_SCHEDULES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.get_schedule("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(prevgate.SCREENING_SCHEDULES)
        ghost["ghost"] = {"name": "g", "interval_months": 6,
                          "eligible_from_age": 18,
                          "ratified_by": ("one",)}
        with self.assertRaises(prevgate.PrevError):
            prevgate.get_schedule("ghost", ghost)

    def test_bool_code_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.get_schedule(True)


class TestFourEyes(unittest.TestCase):
    def test_propose_draft_never_applies(self):
        reg = copy.deepcopy(prevgate.SCREENING_SCHEDULES)
        draft = prevgate.propose_schedule(
            "prostate-screen", {"name": "Prostate Screen",
                                "interval_months": 24,
                                "eligible_from_age": 40},
            proposer="prev-sade", registry=reg)
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("prostate-screen", reg)

    def test_duplicate_refuses(self):
        reg = copy.deepcopy(prevgate.SCREENING_SCHEDULES)
        with self.assertRaises(prevgate.PrevError):
            prevgate.propose_schedule(
                "bp-screen", {"name": "x", "interval_months": 6,
                              "eligible_from_age": 18},
                proposer="prev-sade", registry=reg)

    def test_bad_interval_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.propose_schedule(
                "x", {"name": "x", "interval_months": True,
                      "eligible_from_age": 18},
                proposer="prev-sade")

    def test_self_ratify_refuses(self):
        draft = prevgate.propose_schedule(
            "x", {"name": "x", "interval_months": 6,
                  "eligible_from_age": 18},
            proposer="prev-sade")
        with self.assertRaises(prevgate.PrevError):
            prevgate.ratify_schedule(draft, ratifier="prev-sade")

    def test_ratify_applies(self):
        reg = {}
        draft = prevgate.propose_schedule(
            "x", {"name": "x", "interval_months": 6,
                  "eligible_from_age": 18},
            proposer="prev-sade", registry=reg)
        out = prevgate.ratify_schedule(draft, ratifier="prev-tunde",
                                       registry=reg)
        self.assertEqual(out["status"], "RATIFIED")
        self.assertEqual(len(reg["x"]["ratified_by"]), 2)


class TestStatus(unittest.TestCase):
    def test_current_within_interval(self):
        out = prevgate.screening_status(
            "bp-screen", last_screened_month=10, current_month=16,
            member_age=40)
        self.assertFalse(out["escalated"])
        self.assertEqual(out["months_overdue"], 0)

    def test_overdue_escalates_naming_months(self):
        out = prevgate.screening_status(
            "bp-screen", last_screened_month=10, current_month=30,
            member_age=40)
        self.assertTrue(out["escalated"])
        self.assertEqual(out["months_overdue"], 8)

    def test_backwards_clock_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.screening_status(
                "bp-screen", last_screened_month=30,
                current_month=10, member_age=40)

    def test_ineligible_age(self):
        out = prevgate.screening_status(
            "cervical-screen", last_screened_month=1,
            current_month=2, member_age=20)
        self.assertFalse(out["eligible"])

    def test_bool_month_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.screening_status(
                "bp-screen", last_screened_month=True,
                current_month=10, member_age=40)

    def test_bool_age_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.screening_status(
                "bp-screen", last_screened_month=1,
                current_month=10, member_age=True)


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(prevgate.PrevError):
            prevgate.verify_status(
                "bp-screen", last_screened_month=1, current_month=2,
                member_age=40, reporter="prev-sade",
                auditor="prev-sade")

    def test_verify_overridden_never(self):
        out = prevgate.verify_status(
            "bp-screen", last_screened_month=1, current_month=20,
            member_age=40, reporter="prev-sade", auditor="prev-tunde")
        self.assertIs(out["overridden"], False)
        self.assertEqual(out["months_overdue"], 7)


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = prevgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["schedule_count"], 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/panelcare"])
        self.assertEqual(c["adopted_from_birth"], "wave 58 (ADR-0122)")


if __name__ == "__main__":
    unittest.main()
