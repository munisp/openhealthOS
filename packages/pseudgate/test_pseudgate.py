"""Tests for pseudgate (ADR-0127)."""

import copy
import unittest

import pseudgate

ROW = {"patient_id": "PAT-001", "birth_day": 1985,
       "note": "free text"}
VISIT = {"visit_id": "V-1", "patient_id": "PAT-001",
         "admit_day": 100, "discharge_day": 105, "ward": "3W"}


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(pseudgate.TABLE_POLICIES),
                         ["clarity-patient", "clarity-visit",
                          "omop-measurement"])

    def test_all_ratified(self):
        for entry in pseudgate.TABLE_POLICIES.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_table_refuses(self):
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.get_policy("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(pseudgate.TABLE_POLICIES)
        ghost["ghost"] = {"id_cols": ("x",), "date_cols": (),
                          "empty_over_90": False,
                          "ratified_by": ("one",)}
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.get_policy("ghost", ghost)

    def test_unknown_salt_refuses(self):
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.get_salt("ghost-salt")


class TestPseudonymize(unittest.TestCase):
    def test_stable_across_reruns(self):
        a = pseudgate.pseudonymize_row(
            "clarity-patient", ROW, salt_id="salt-canned-1",
            current_year=2026)
        b = pseudgate.pseudonymize_row(
            "clarity-patient", ROW, salt_id="salt-canned-1",
            current_year=2026)
        self.assertEqual(a["row"]["patient_id"],
                         b["row"]["patient_id"])
        self.assertEqual(a["shift_days"], b["shift_days"])
        self.assertTrue(a["row"]["patient_id"].startswith("PSE-"))

    def test_never_reuses_real_id(self):
        out = pseudgate.pseudonymize_row(
            "clarity-patient", ROW, salt_id="salt-canned-1",
            current_year=2026)
        self.assertNotIn("PAT-001", out["row"]["patient_id"])

    def test_interval_preserved(self):
        out = pseudgate.pseudonymize_row(
            "clarity-visit", VISIT, salt_id="salt-canned-1",
            current_year=2026)
        r = out["row"]
        self.assertEqual(r["discharge_day"] - r["admit_day"],
                         VISIT["discharge_day"] - VISIT["admit_day"])

    def test_over_90_emptied(self):
        row = {"patient_id": "PAT-9", "birth_day": 1930,
               "note": "x"}
        out = pseudgate.pseudonymize_row(
            "clarity-patient", row, salt_id="salt-canned-1",
            current_year=2026)
        self.assertIsNone(out["row"]["birth_day"])

    def test_unmapped_columns_named(self):
        out = pseudgate.pseudonymize_row(
            "clarity-patient", ROW, salt_id="salt-canned-1",
            current_year=2026)
        self.assertEqual(out["unmapped_columns"], ["note"])
        self.assertEqual(out["row"]["note"], "free text")

    def test_missing_id_refuses(self):
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.pseudonymize_row(
                "clarity-patient", {"birth_day": 1985},
                salt_id="salt-canned-1", current_year=2026)

    def test_bool_date_refuses(self):
        bad = dict(ROW)
        bad["birth_day"] = True
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.pseudonymize_row(
                "clarity-patient", bad, salt_id="salt-canned-1",
                current_year=2026)

    def test_bool_year_refuses(self):
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.pseudonymize_row(
                "clarity-patient", ROW, salt_id="salt-canned-1",
                current_year=True)


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(pseudgate.PseudError):
            pseudgate.verify_row(
                "clarity-patient", ROW, salt_id="salt-canned-1",
                current_year=2026, reporter="psd-a",
                auditor="psd-a")

    def test_overridden_never(self):
        out = pseudgate.verify_row(
            "clarity-patient", ROW, salt_id="salt-canned-1",
            current_year=2026, reporter="psd-a", auditor="psd-b")
        self.assertIs(out["overridden"], False)


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = pseudgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["table_count"], 3)
        self.assertEqual(c["salt_count"], 1)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/lakehouse"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 63 (ADR-0127)")


if __name__ == "__main__":
    unittest.main()
