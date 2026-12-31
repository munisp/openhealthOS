"""limitgate tests (ADR-0142)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import limitgate  # noqa: E402


class TestAllowances(unittest.TestCase):
    def test_closed_four_eyes(self):
        for p in limitgate.ALLOWANCES:
            self.assertGreaterEqual(
                len(limitgate.get_allowance(p)["ratified_by"]), 2)

    def test_unknown_purpose_refuses(self):
        with self.assertRaises(limitgate.LimitError) as ctx:
            limitgate.get_allowance("vibe")
        self.assertIn("absence is not permission",
                      str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"vibe": {"allowed": (), "ratified_by": ("one",)}}
        with self.assertRaises(limitgate.LimitError):
            limitgate.get_allowance("vibe", ghost)


class TestCheck(unittest.TestCase):
    def test_within_allowance(self):
        r = limitgate.check_manifest(
            [{"field": "diagnosis", "field_class": "condition"},
             {"field": "visit", "field_class": "encounter-date"}],
            "registry-submission")
        self.assertEqual(r["verdict"], "WITHIN-ALLOWANCE")
        self.assertEqual(r["refused"], [])

    def test_over_disclosure_refuses_named(self):
        r = limitgate.check_manifest(
            [{"field": "diagnosis", "field_class": "condition"},
             {"field": "mrn", "field_class": "identifier"}],
            "registry-submission")
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertEqual(r["refused"][0]["field"], "mrn")
        self.assertIn("mrn", r["refusal"])

    def test_empty_manifest_refuses(self):
        with self.assertRaises(limitgate.LimitError):
            limitgate.check_manifest([], "payer-audit")

    def test_untyped_field_refuses(self):
        with self.assertRaises(limitgate.LimitError):
            limitgate.check_manifest(["diagnosis"],
                                     "payer-audit")

    def test_deterministic(self):
        fields = [{"field": "mrn", "field_class": "identifier"}]
        a = limitgate.check_manifest(fields, "research-extract")
        b = limitgate.check_manifest(fields, "research-extract")
        self.assertEqual(a, b)


class TestRequire(unittest.TestCase):
    def test_fail_closed(self):
        with self.assertRaises(limitgate.LimitError) as ctx:
            limitgate.require_within_allowance(
                [{"field": "mrn", "field_class": "identifier"}],
                "research-extract")
        self.assertIn("over-disclosure refuses",
                      str(ctx.exception))

    def test_passes(self):
        r = limitgate.require_within_allowance(
            [{"field": "dx", "field_class": "condition"}],
            "research-extract")
        self.assertEqual(r["verdict"], "WITHIN-ALLOWANCE")


class TestCensus(unittest.TestCase):
    def test_posture_and_census(self):
        self.assertFalse(any(limitgate.POSTURE.values()))
        c = limitgate.census()
        self.assertEqual(c["package"], "limitgate")
        self.assertEqual(c["purpose_count"], 4)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
