"""Tests for huskgate — native-shell bundle integrity (ADR-0156)."""

import unittest

import huskgate

DIGEST = "a" * 64
OTHER = "b" * 64


class TestRegistry(unittest.TestCase):
    def test_get_shell(self):
        sh = huskgate.get_shell("android-shell")
        self.assertIn("bundle-pwa.sh", sh["bundle_script"])

    def test_unknown_refuses_named(self):
        with self.assertRaises(huskgate.HuskError) as ctx:
            huskgate.get_shell("windows-shell")
        self.assertIn("windows-shell", str(ctx.exception))

    def test_all_ratified_four_eyes(self):
        for s in huskgate.SHELLS:
            self.assertEqual(
                len(huskgate.get_shell(s)["ratified_by"]), 2)


class TestVerify(unittest.TestCase):
    def test_identical(self):
        res = huskgate.verify_bundle("android-shell",
                                     DIGEST, DIGEST)
        self.assertTrue(res["identical"])
        self.assertEqual(res["status"], "VERIFIED")

    def test_drift_named(self):
        res = huskgate.verify_bundle("ios-shell",
                                     DIGEST, OTHER)
        self.assertFalse(res["identical"])
        self.assertEqual(res["status"], "DRIFT")
        self.assertIn("ios-shell", res["named"])

    def test_bad_digest_refuses(self):
        with self.assertRaises(huskgate.HuskError):
            huskgate.verify_bundle("android-shell",
                                   DIGEST, "nothex")


class TestAudit(unittest.TestCase):
    def test_all_verified(self):
        res = huskgate.audit_shells(
            {"android-shell": {"pwa": DIGEST, "bundle": DIGEST},
             "ios-shell": {"pwa": DIGEST, "bundle": DIGEST}})
        self.assertEqual(res["status"], "VERIFIED")
        self.assertEqual(res["drift"], [])

    def test_one_drift_fails_named(self):
        res = huskgate.audit_shells(
            {"android-shell": {"pwa": DIGEST, "bundle": DIGEST},
             "ios-shell": {"pwa": DIGEST, "bundle": OTHER}})
        self.assertEqual(res["status"], "DRIFT")
        self.assertEqual(res["drift"], ["ios-shell"])

    def test_undeclared_shell_refuses(self):
        with self.assertRaises(huskgate.HuskError) as ctx:
            huskgate.audit_shells(
                {"android-shell": {"pwa": DIGEST,
                                   "bundle": DIGEST},
                 "ios-shell": {"pwa": DIGEST, "bundle": DIGEST},
                 "vibes-shell": {"pwa": DIGEST,
                                 "bundle": DIGEST}})
        self.assertIn("vibes-shell", str(ctx.exception))

    def test_census(self):
        c = huskgate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["shell_count"], 2)


if __name__ == "__main__":
    unittest.main()
