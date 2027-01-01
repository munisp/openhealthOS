"""Tests for designgate — design-token governance rail (ADR-0154)."""

import unittest

import designgate


class TestRegistry(unittest.TestCase):
    def test_get_token(self):
        t = designgate.get_token("color-accent")
        self.assertEqual(t["value"], "#1b5e20")
        self.assertEqual(len(t["ratified_by"]), 2)

    def test_unknown_refuses_named(self):
        with self.assertRaises(designgate.DesignError) as ctx:
            designgate.get_token("color-vibes")
        self.assertIn("color-vibes", str(ctx.exception))

    def test_all_ratified_four_eyes(self):
        for t in designgate.TOKENS:
            self.assertEqual(
                len(designgate.get_token(t)["ratified_by"]), 2)


class TestDigest(unittest.TestCase):
    def test_digest_deterministic(self):
        self.assertEqual(designgate.theme_digest(),
                         designgate.theme_digest())
        self.assertEqual(len(designgate.theme_digest()), 64)

    def test_verify_theme_ok(self):
        declared = {k: v["value"]
                    for k, v in designgate.TOKENS.items()}
        res = designgate.verify_theme(declared)
        self.assertEqual(res["status"], "VERIFIED")
        self.assertEqual(res["tokens"], 6)

    def test_drift_named(self):
        declared = {k: v["value"]
                    for k, v in designgate.TOKENS.items()}
        declared["color-accent"] = "#0000ff"
        with self.assertRaises(designgate.DesignError) as ctx:
            designgate.verify_theme(declared)
        self.assertIn("color-accent", str(ctx.exception))

    def test_missing_named(self):
        with self.assertRaises(designgate.DesignError) as ctx:
            designgate.verify_theme({"color-ink": "#1a1a1a"})
        self.assertIn("color-surface", str(ctx.exception))

    def test_undeclared_refuses(self):
        declared = {k: v["value"]
                    for k, v in designgate.TOKENS.items()}
        declared["color-vibes"] = "#fff"
        with self.assertRaises(designgate.DesignError) as ctx:
            designgate.verify_theme(declared)
        self.assertIn("color-vibes", str(ctx.exception))


class TestContrastSeam(unittest.TestCase):
    def test_pairs_pass_through_a11ygate(self):
        rep = designgate.token_contrast_report()
        self.assertTrue(rep["all_pass"])
        self.assertEqual(len(rep["checks"]), 3)
        self.assertIn("a11ygate@", rep["engine"])

    def test_ratios_computed(self):
        rep = designgate.token_contrast_report()
        ink = [c for c in rep["checks"]
               if c["pair"][0] == "color-ink"][0]
        self.assertGreaterEqual(ink["ratio"], ink["floor"])

    def test_census(self):
        c = designgate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["token_count"], 6)
        self.assertEqual(len(c["theme_digest"]), 64)


if __name__ == "__main__":
    unittest.main()
