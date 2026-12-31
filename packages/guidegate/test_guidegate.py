"""guidegate tests (ADR-0141)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))

import guidegate  # noqa: E402


class TestGuidelines(unittest.TestCase):
    def test_closed_four_eyes(self):
        for g in guidegate.GUIDELINES:
            self.assertGreaterEqual(
                len(guidegate.get_guideline(g)["ratified_by"]), 2)

    def test_unknown_refuses(self):
        with self.assertRaises(guidegate.GuideError) as ctx:
            guidegate.get_guideline("vibe")
        self.assertIn("candidates", str(ctx.exception))

    def test_unratified_refuses(self):
        ghost = {"vibe": {"name": "v", "ratified_by": ("one",),
                          "sections": {}}}
        with self.assertRaises(guidegate.GuideError):
            guidegate.get_guideline("vibe", ghost)


class TestPropose(unittest.TestCase):
    def test_verbatim_citation(self):
        r = guidegate.propose_recommendation(
            "who-anc-2026", "anc-ifa",
            "iron and folic acid supplementation")
        self.assertEqual(r["status"], "DRAFT")
        self.assertEqual(r["commits"], 0)

    def test_paraphrase_refuses(self):
        with self.assertRaises(guidegate.GuideError) as ctx:
            guidegate.propose_recommendation(
                "who-anc-2026", "anc-ifa", "iron tablets daily")
        self.assertIn("paraphrase", str(ctx.exception))

    def test_unknown_section_refuses(self):
        with self.assertRaises(guidegate.GuideError) as ctx:
            guidegate.propose_recommendation(
                "who-anc-2026", "anc-vibes", "x")
        self.assertIn("candidates", str(ctx.exception))


class TestConcordance(unittest.TestCase):
    def test_concordant(self):
        c = guidegate.concordance(
            ["anc-8-contacts", "anc-ifa"], "who-anc-2026")
        self.assertEqual(c["verdict"], "concordant")
        self.assertEqual(c["deviant_sections"], [])

    def test_deviant_named(self):
        c = guidegate.concordance(["anc-ifa"], "who-anc-2026")
        self.assertEqual(c["verdict"], "deviant")
        self.assertEqual(c["deviant_sections"], ["anc-8-contacts"])

    def test_unknown_absence(self):
        c = guidegate.concordance([], "who-anc-2026")
        self.assertEqual(c["verdict"], "unknown")

    def test_unratified_action_refuses(self):
        with self.assertRaises(guidegate.GuideError):
            guidegate.concordance(["anc-vibes"], "who-anc-2026")

    def test_deterministic(self):
        a = guidegate.concordance(["anc-ifa"], "who-anc-2026")
        b = guidegate.concordance(["anc-ifa"], "who-anc-2026")
        self.assertEqual(a, b)


class TestVerifyCensus(unittest.TestCase):
    def test_self_audit_refuses(self):
        c = guidegate.concordance(["anc-ifa"], "who-anc-2026")
        with self.assertRaises(guidegate.GuideError):
            guidegate.verify_concordance(c, reporter="a",
                                         auditor="a")

    def test_verify_ok(self):
        c = guidegate.concordance(["anc-ifa"], "who-anc-2026")
        v = guidegate.verify_concordance(c, reporter="a",
                                         auditor="b")
        self.assertFalse(v["overridden"])

    def test_posture_and_census(self):
        self.assertFalse(any(guidegate.POSTURE.values()))
        c = guidegate.census()
        self.assertEqual(c["package"], "guidegate")
        self.assertEqual(c["guideline_count"], 2)
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
