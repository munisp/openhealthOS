"""Tests for the opsgate rail (ADR-0151)."""

import unittest

import opsgate

D = "a" * 64
MANIFEST = {"name": "nightly-2026-12-31", "digest": D}


class TestAreas(unittest.TestCase):
    def test_areas_closed_four_eyes(self):
        a = opsgate.get_area("backup-restore")
        self.assertEqual(sorted(a["required"]),
                         ["checksum-manifest", "restore-drill"])
        with self.assertRaises(opsgate.OpsError) as ctx:
            opsgate.get_area("vibes-area")
        self.assertIn("vibes-area", str(ctx.exception))

    def test_full_coverage_passes(self):
        res = opsgate.audit_area(
            "backup-restore",
            {"restore-drill": "drills/2026-12.json",
             "checksum-manifest": "manifests/nightly.json"})
        self.assertEqual(res["status"], "COVERED")

    def test_missing_kind_refuses_named(self):
        with self.assertRaises(opsgate.OpsError) as ctx:
            opsgate.audit_area(
                "backup-restore",
                {"checksum-manifest": "manifests/nightly.json"})
        self.assertIn("restore-drill", str(ctx.exception))

    def test_undeclared_kind_refuses(self):
        with self.assertRaises(opsgate.OpsError) as ctx:
            opsgate.audit_area(
                "backup-restore",
                {"restore-drill": "x", "checksum-manifest": "y",
                 "vibes": "z"})
        self.assertIn("vibes", str(ctx.exception))


class TestDrill(unittest.TestCase):
    def test_replay_identical_passes(self):
        res = opsgate.restore_drill(
            MANIFEST, lambda m: {"digest": m["digest"]})
        self.assertTrue(res["replay_identical"])
        self.assertEqual(res["status"], "RESTORED")

    def test_mismatch_named(self):
        res = opsgate.restore_drill(
            MANIFEST, lambda m: {"digest": "b" * 64})
        self.assertFalse(res["replay_identical"])
        self.assertIn("nightly-2026-12-31", res["mismatch"])

    def test_non_callable_restorer_refuses(self):
        with self.assertRaises(opsgate.OpsError):
            opsgate.restore_drill(MANIFEST, "ambient")

    def test_bad_manifest_refuses(self):
        with self.assertRaises(opsgate.OpsError):
            opsgate.restore_drill({"name": "x"}, lambda m: m)

    def test_census(self):
        c = opsgate.census()
        self.assertEqual(c["area_count"], 4)
        self.assertEqual(c["kind_count"], 4)
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
