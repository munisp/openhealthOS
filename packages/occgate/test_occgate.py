"""Tests for occgate (ADR-0121)."""

import copy
import unittest

import occgate


def _cohort(n, unfit=0):
    return [{"worker": "w%d" % i, "fit": i >= unfit,
             "certified_on": 1} for i in range(n)]


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(occgate.MANDATED_TESTS),
                         ["commercial-drivers", "food-handlers",
                          "pre-employment"])

    def test_all_ratified(self):
        for entry in occgate.MANDATED_TESTS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.get_mandate("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(occgate.MANDATED_TESTS)
        ghost["ghost"] = {"name": "g", "tests": ["x"],
                          "renewal_months": 1, "ratified_by": ("one",)}
        with self.assertRaises(occgate.OccError):
            occgate.get_mandate("ghost", ghost)

    def test_bool_kind_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.get_mandate(True)


class TestFourEyes(unittest.TestCase):
    def test_propose_is_draft_never_applies(self):
        reg = copy.deepcopy(occgate.MANDATED_TESTS)
        draft = occgate.propose_mandate(
            "miners", {"name": "Miners Panel",
                       "tests": ["spirometry"], "renewal_months": 12},
            proposer="occ-sade", registry=reg)
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("miners", reg)

    def test_duplicate_refuses(self):
        reg = copy.deepcopy(occgate.MANDATED_TESTS)
        with self.assertRaises(occgate.OccError):
            occgate.propose_mandate("food-handlers",
                                    {"name": "x", "tests": ["y"],
                                     "renewal_months": 6},
                                    proposer="occ-sade", registry=reg)

    def test_self_ratify_refuses(self):
        draft = occgate.propose_mandate(
            "miners", {"name": "Miners Panel",
                       "tests": ["spirometry"], "renewal_months": 12},
            proposer="occ-sade")
        with self.assertRaises(occgate.OccError):
            occgate.ratify_mandate(draft, ratifier="occ-sade")

    def test_ratify_applies(self):
        reg = {}
        draft = occgate.propose_mandate(
            "miners", {"name": "Miners Panel",
                       "tests": ["spirometry"], "renewal_months": 12},
            proposer="occ-sade", registry=reg)
        out = occgate.ratify_mandate(draft, ratifier="occ-tunde",
                                     registry=reg)
        self.assertEqual(out["status"], "RATIFIED")
        self.assertEqual(len(reg["miners"]["ratified_by"]), 2)

    def test_proposal_without_tests_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.propose_mandate("x", {"name": "x",
                                          "renewal_months": 1},
                                    proposer="occ-sade")

    def test_bad_renewal_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.propose_mandate("x", {"name": "x", "tests": ["y"],
                                          "renewal_months": True},
                                    proposer="occ-sade")


class TestCohortCensus(unittest.TestCase):
    def test_counts(self):
        out = occgate.cohort_census("food-handlers", _cohort(10, 3))
        self.assertEqual(out["fit"], 7)
        self.assertEqual(out["unfit"], 3)
        self.assertEqual(out["cohort_size"], 10)

    def test_below_k_floor_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.cohort_census("food-handlers", _cohort(4))

    def test_bool_cohort_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.cohort_census("food-handlers", True)

    def test_record_without_fit_refuses(self):
        cohort = _cohort(5)
        cohort[0] = {"worker": "w0", "certified_on": 1}
        with self.assertRaises(occgate.OccError):
            occgate.cohort_census("food-handlers", cohort)

    def test_prose_fit_refuses(self):
        cohort = _cohort(5)
        cohort[0]["fit"] = "probably"
        with self.assertRaises(occgate.OccError):
            occgate.cohort_census("food-handlers", cohort)


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.verify_census("food-handlers", _cohort(5),
                                  reporter="occ-sade",
                                  auditor="occ-sade")

    def test_blank_party_refuses(self):
        with self.assertRaises(occgate.OccError):
            occgate.verify_census("food-handlers", _cohort(5),
                                  reporter=" ", auditor="occ-tunde")

    def test_verify_overridden_never(self):
        out = occgate.verify_census("food-handlers", _cohort(6, 1),
                                    reporter="occ-sade",
                                    auditor="occ-tunde")
        self.assertIs(out["overridden"], False)
        self.assertEqual(out["unfit"], 1)


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = occgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["mandate_count"], 3)
        self.assertEqual(c["k_floor"], 5)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/ohsdk"])
        self.assertEqual(c["adopted_from_birth"], "wave 57 (ADR-0121)")


if __name__ == "__main__":
    unittest.main()
