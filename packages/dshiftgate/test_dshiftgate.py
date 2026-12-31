"""Tests for dshiftgate (ADR-0128)."""

import copy
import unittest

import dshiftgate

DATES = {"acquisition_day": 100, "presentation_day": 103}


class TestRegistry(unittest.TestCase):
    def test_closed_modalities(self):
        self.assertEqual(sorted(dshiftgate.MODALITIES),
                         ["ct", "us", "xr"])

    def test_closed_modes(self):
        self.assertEqual(sorted(dshiftgate.TEXT_DETECTION_MODES),
                         ["fast", "flagged", "standard"])

    def test_all_ratified(self):
        for reg in (dshiftgate.MODALITIES,
                    dshiftgate.TEXT_DETECTION_MODES):
            for entry in reg.values():
                self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_modality_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.get_modality("ghost")

    def test_unknown_mode_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.get_mode("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(dshiftgate.MODALITIES)
        ghost["ghost"] = {"name": "g", "date_fields": ("x",),
                          "ratified_by": ("one",)}
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.get_modality("ghost", ghost)


class TestDeriveShift(unittest.TestCase):
    def test_deterministic_positive(self):
        a = dshiftgate.derive_shift("study-1")
        self.assertEqual(a, dshiftgate.derive_shift("study-1"))
        self.assertGreaterEqual(a, 1)
        self.assertLessEqual(a, 365)

    def test_bool_key_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.derive_shift(True)


class TestShiftStudy(unittest.TestCase):
    def test_interval_check_true(self):
        out = dshiftgate.shift_study("xr", DATES, shift_days=40,
                                     detection_mode="standard")
        self.assertTrue(out["interval_check"])
        self.assertEqual(out["shifted"]["acquisition_day"], 140)
        self.assertEqual(out["shifted"]["presentation_day"], 143)

    def test_derived_shift_stable(self):
        a = dshiftgate.shift_study("xr", DATES, study_key="study-1",
                                   detection_mode="standard")
        b = dshiftgate.shift_study("xr", DATES, study_key="study-1",
                                   detection_mode="standard")
        self.assertEqual(a["shift_days"], b["shift_days"])

    def test_no_shift_no_key_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.shift_study("xr", DATES,
                                   detection_mode="standard")

    def test_bool_shift_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.shift_study("xr", DATES, shift_days=True,
                                   detection_mode="standard")

    def test_missing_field_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.shift_study("xr",
                                   {"acquisition_day": 100},
                                   shift_days=10,
                                   detection_mode="standard")

    def test_flagged_mode_stated(self):
        out = dshiftgate.shift_study("xr", DATES, shift_days=10,
                                     detection_mode="flagged")
        self.assertFalse(out["covers_all_frames"])
        self.assertIn("NOT masked", out["note"])

    def test_standard_mode_covers_all(self):
        out = dshiftgate.shift_study("xr", DATES, shift_days=10,
                                     detection_mode="standard")
        self.assertTrue(out["covers_all_frames"])


class TestVerify(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(dshiftgate.DshiftError):
            dshiftgate.verify_shift("xr", DATES, shift_days=10,
                                    detection_mode="standard",
                                    reporter="dsh-a",
                                    auditor="dsh-a")

    def test_overridden_never(self):
        out = dshiftgate.verify_shift("xr", DATES, shift_days=10,
                                      detection_mode="standard",
                                      reporter="dsh-a",
                                      auditor="dsh-b")
        self.assertIs(out["overridden"], False)
        self.assertTrue(out["interval_check"])


class TestCensus(unittest.TestCase):
    def test_census_pins(self):
        c = dshiftgate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["modality_count"], 3)
        self.assertEqual(len(c["detection_modes"]), 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/dicomport"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 64 (ADR-0128)")


if __name__ == "__main__":
    unittest.main()
