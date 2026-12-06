"""Unit tests for disclosuregate (ADR-0110)."""
import unittest

from disclosuregate import (
    DisclosureRefusal,
    ERROR_DISCLOSURES, DISCLOSURE_TEXT,
    report_disclosure, disclosures_for_tier,
    assert_disclosed, assert_rate_never_zero, graduate_rate,
    disclosure_report, census,
)


def _draft(**over):
    d = {"id": "cxr-draft-1", "text": "Draft findings…",
         "disclosure": DISCLOSURE_TEXT}
    d.update(over)
    return d


class TestDisclosureRegistry(unittest.TestCase):
    def test_report_disclosure(self):
        d = report_disclosure("factual-error-medgemma-1")
        self.assertEqual(d["rate"], 0.15)
        self.assertEqual(d["status"], "vendor-stated-unverified")

    def test_unknown_refuses_naming_candidates(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            report_disclosure("factual-error-medgemma-2")
        self.assertIn("factual-error-medgemma-1", str(ctx.exception))

    def test_disclosures_for_mobile_tier(self):
        listing = disclosures_for_tier("mobile-4b")
        self.assertEqual(listing["count"], 2)
        self.assertFalse(listing["none"])

    def test_disclosures_for_hub_tier(self):
        listing = disclosures_for_tier("hub-27b")
        self.assertEqual(listing["count"], 1)
        self.assertEqual(listing["disclosures"][0]["id"],
                         "factual-error-medgemma-1")


class TestAssertDisclosed(unittest.TestCase):
    def test_disclosed_passes(self):
        self.assertTrue(assert_disclosed(_draft())["disclosed"])

    def test_undisclosed_refuses(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            assert_disclosed(_draft(disclosure=None))
        self.assertIn("R4.3", str(ctx.exception))

    def test_stripped_disclosure_refuses(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            assert_disclosed(_draft(disclosure="Draft. Be careful."))
        self.assertIn("stripped", str(ctx.exception))

    def test_empty_text_refuses(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            assert_disclosed(_draft(text="  "))
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_non_dict_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            assert_disclosed("a string draft")


class TestRateNeverZero(unittest.TestCase):
    def test_rate_ok(self):
        self.assertEqual(assert_rate_never_zero(0.15)["rate"], 0.15)

    def test_zero_refuses(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            assert_rate_never_zero(0)
        self.assertIn("infallible", str(ctx.exception))

    def test_negative_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            assert_rate_never_zero(-0.1)

    def test_missing_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            assert_rate_never_zero(None)

    def test_bool_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            assert_rate_never_zero(True)

    def test_one_or_more_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            assert_rate_never_zero(1.0)


class TestGraduateRate(unittest.TestCase):
    def test_graduation_four_eyes(self):
        out = graduate_rate(
            "factual-error-medgemma-1", 0.09,
            evidence={"proposer": "dr-amina", "approver": "dr-bello"})
        self.assertEqual(out["status"], "estate-measured")
        self.assertEqual(out["rate"], 0.09)

    def test_self_ratified_refuses(self):
        with self.assertRaises(DisclosureRefusal) as ctx:
            graduate_rate("factual-error-medgemma-1", 0.09,
                          evidence={"proposer": "a", "approver": "a"})
        self.assertIn("four-eyes", str(ctx.exception))

    def test_unnamed_evidence_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            graduate_rate("factual-error-medgemma-1", 0.09,
                          evidence={"proposer": "a"})

    def test_no_evidence_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            graduate_rate("factual-error-medgemma-1", 0.09,
                          evidence=None)

    def test_zero_new_rate_refuses(self):
        with self.assertRaises(DisclosureRefusal):
            graduate_rate("factual-error-medgemma-1", 0,
                          evidence={"proposer": "a", "approver": "b"})


class TestDisclosureReport(unittest.TestCase):
    def test_report_computes(self):
        report = disclosure_report("mobile-4b",
                                   [_draft(), _draft(id="d2")])
        self.assertEqual(report["disclosure_count"], 2)
        self.assertEqual(report["draft_count"], 2)
        self.assertEqual(report["undisclosed"], 0)
        self.assertEqual(report["vendor_stated_rates"], 2)

    def test_report_refuses_undisclosed_draft(self):
        with self.assertRaises(DisclosureRefusal):
            disclosure_report("mobile-4b",
                              [_draft(disclosure=None)])

    def test_hub_report_single_disclosure(self):
        report = disclosure_report("hub-27b", [_draft()])
        self.assertEqual(report["disclosure_count"], 1)


class TestCensus(unittest.TestCase):
    def test_posture_all_false(self):
        posture = census()["posture"]
        self.assertEqual(len(posture), 6)
        self.assertFalse(any(posture.values()))

    def test_disclosure_ids_sorted(self):
        self.assertEqual(census()["disclosure_ids"],
                         sorted(d["id"] for d in ERROR_DISCLOSURES))

    def test_adopters_stated(self):
        c = census()
        self.assertEqual(c["adopters"], ["packages/medgemma"])
        self.assertIn("wave 46", c["adopted_from_birth"])
        self.assertIn("census scope stated", c["adoption_scope"])


if __name__ == "__main__":
    unittest.main()
