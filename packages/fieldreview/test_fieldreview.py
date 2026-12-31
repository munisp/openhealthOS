"""Tests for fieldreview (ADR-0126)."""

import copy
import unittest

import fieldreview

VALUES = {
    "primary-site": {"value": "C50.4", "source": "ai-suggested"},
    "histologic-type": {"value": "8720", "source": "ai-suggested"},
    "date-of-diagnosis": {"value": "2026-01-15",
                          "source": "human-typed"},
    "laterality": {"value": "left", "source": "human-typed"},
    "treatment-first-course": {"value": "surgery",
                               "source": "human-typed"},
}


def _case():
    return fieldreview.open_case("naaccr-tumor-core", values=VALUES)


class TestRegistry(unittest.TestCase):
    def test_closed_three(self):
        self.assertEqual(sorted(fieldreview.FIELD_SETS),
                         ["discharge-core", "ips-summary-core",
                          "naaccr-tumor-core"])

    def test_all_ratified(self):
        for entry in fieldreview.FIELD_SETS.values():
            self.assertGreaterEqual(len(entry["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.get_field_set("ghost")

    def test_unratified_refuses(self):
        ghost = copy.deepcopy(fieldreview.FIELD_SETS)
        ghost["ghost"] = {"name": "g", "fields": ("x",),
                          "ratified_by": ("one",)}
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.get_field_set("ghost", ghost)


class TestOpenCase(unittest.TestCase):
    def test_open_all_unreviewed(self):
        case = _case()
        self.assertTrue(all(not f["reviewed"]
                            for f in case["state"].values()))

    def test_missing_source_refuses(self):
        bad = dict(VALUES)
        bad["primary-site"] = {"value": "C50.4"}
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.open_case("naaccr-tumor-core", values=bad)

    def test_mixed_source_refuses(self):
        bad = dict(VALUES)
        bad["primary-site"] = {"value": "C50.4",
                               "source": "ai-or-human"}
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.open_case("naaccr-tumor-core", values=bad)


class TestMarkReviewed(unittest.TestCase):
    def test_explicit_mark(self):
        case = _case()
        out = fieldreview.mark_reviewed(case, "primary-site",
                                        by="rev-amina")
        self.assertTrue(out["reviewed"])
        self.assertFalse(out["was_already"])

    def test_ratchet_repeat_is_noop(self):
        case = _case()
        fieldreview.mark_reviewed(case, "primary-site",
                                  by="rev-amina")
        out = fieldreview.mark_reviewed(case, "primary-site",
                                        by="rev-tunde")
        self.assertTrue(out["was_already"])
        self.assertIn("never resets", out["note"])

    def test_unknown_field_refuses(self):
        case = _case()
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.mark_reviewed(case, "ghost", by="rev-amina")

    def test_anonymous_refuses(self):
        case = _case()
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.mark_reviewed(case, "primary-site", by=" ")


class TestComments(unittest.TestCase):
    def test_chain_roundtrip(self):
        case = _case()
        fieldreview.add_comment(case, "histologic-type",
                                "confirm ICD-O-3", by="rev-amina")
        fieldreview.add_comment(case, "histologic-type",
                                "confirmed 8720", by="rev-tunde")
        out = fieldreview.verify_comment_chain(case)
        self.assertTrue(out["intact"])
        self.assertEqual(out["links"], 2)

    def test_tamper_named(self):
        case = _case()
        fieldreview.add_comment(case, "histologic-type",
                                "confirm", by="rev-amina")
        case["comment_chain"][0]["text"] = "edited"
        with self.assertRaises(fieldreview.FieldReviewError) as ctx:
            fieldreview.verify_comment_chain(case)
        self.assertIn("link 0", str(ctx.exception))

    def test_comment_unknown_field_refuses(self):
        case = _case()
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.add_comment(case, "ghost", "x", by="rev-amina")


class TestCensus(unittest.TestCase):
    def test_counts(self):
        case = _case()
        fieldreview.mark_reviewed(case, "primary-site",
                                  by="rev-amina")
        fieldreview.mark_reviewed(case, "laterality", by="rev-amina")
        out = fieldreview.review_census(case)
        self.assertEqual(out["reviewed"], 2)
        self.assertEqual(out["unreviewed"], 3)
        self.assertEqual(out["ai_suggested"], 2)
        self.assertIn("date-of-diagnosis", out["unreviewed_fields"])


class TestVerify(unittest.TestCase):
    def test_self_review_refuses(self):
        case = _case()
        with self.assertRaises(fieldreview.FieldReviewError):
            fieldreview.verify_review(case, reporter="rev-amina",
                                      auditor="rev-amina")

    def test_overridden_never(self):
        case = _case()
        out = fieldreview.verify_review(case, reporter="rev-amina",
                                        auditor="rev-tunde")
        self.assertIs(out["overridden"], False)


class TestPackageCensus(unittest.TestCase):
    def test_census_pins(self):
        c = fieldreview.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["field_set_count"], 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False for v in c["posture"].values()))
        self.assertEqual(c["adopters"], ["packages/reviewgate"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 62 (ADR-0126)")


if __name__ == "__main__":
    unittest.main()
