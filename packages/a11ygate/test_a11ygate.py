"""Tests for a11ygate — accessibility governance rail (ADR-0153)."""

import unittest

import a11ygate

EVIDENCE = {c: "audits/pwa-hub/%s.md" % c for c in a11ygate.CRITERIA}


class TestRegistry(unittest.TestCase):
    def test_get_criterion(self):
        c = a11ygate.get_criterion("contrast-minimum")
        self.assertEqual(c["wcag"], "1.4.3")
        self.assertEqual(len(c["ratified_by"]), 2)

    def test_unknown_refuses_named(self):
        with self.assertRaises(a11ygate.A11yError) as ctx:
            a11ygate.get_criterion("vibes")
        self.assertIn("vibes", str(ctx.exception))

    def test_bool_refuses(self):
        with self.assertRaises(a11ygate.A11yError):
            a11ygate.get_criterion(True)

    def test_all_ratified_four_eyes(self):
        for c in a11ygate.CRITERIA:
            self.assertEqual(
                len(a11ygate.get_criterion(c)["ratified_by"]), 2)


class TestAudit(unittest.TestCase):
    def test_covered(self):
        res = a11ygate.audit_surface("pwa-hub", EVIDENCE)
        self.assertEqual(res["status"], "COVERED")
        self.assertEqual(res["counts"]["criteria"], 6)

    def test_missing_refuses_named(self):
        ev = {k: v for k, v in EVIDENCE.items()
              if k != "focus-visible"}
        with self.assertRaises(a11ygate.A11yError) as ctx:
            a11ygate.audit_surface("pwa-hub", ev)
        self.assertIn("focus-visible", str(ctx.exception))

    def test_undeclared_refuses(self):
        with self.assertRaises(a11ygate.A11yError) as ctx:
            a11ygate.audit_surface("pwa-hub",
                                   dict(EVIDENCE, vibes="z"))
        self.assertIn("vibes", str(ctx.exception))


class TestContrast(unittest.TestCase):
    def test_ratio_computed(self):
        res = a11ygate.contrast("#000000", "#ffffff")
        self.assertEqual(res["ratio"], 21.0)
        self.assertTrue(res["aa_normal"])

    def test_gate_refuses_named(self):
        with self.assertRaises(a11ygate.A11yError) as ctx:
            a11ygate.contrast_gate("#777777", "#ffffff")
        msg = str(ctx.exception)
        self.assertIn("4.48", msg)
        self.assertIn("4.5", msg)

    def test_bad_color_refuses(self):
        with self.assertRaises(a11ygate.A11yError):
            a11ygate.contrast("red", "#ffffff")

    def test_census_posture_all_false(self):
        c = a11ygate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["criterion_count"], 6)
        self.assertEqual(c["contrast_floor"], 4.5)


if __name__ == "__main__":
    unittest.main()
