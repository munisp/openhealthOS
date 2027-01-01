"""Tests for the regpack rail (ADR-0148)."""

import unittest

import regpack

EVIDENCE = {"consent-records": "apps/pwa/consentproof.json",
            "data-minimization": "apps/pwa/limitproof.json",
            "breach-notification": "apps/pwa/limitproof.json",
            "subject-access": "apps/pwa/archeproof.json"}


class TestFramework(unittest.TestCase):
    def test_frameworks_closed_four_eyes(self):
        fw = regpack.get_framework("ndpc-2023")
        self.assertEqual(len(fw["requirements"]), 4)
        with self.assertRaises(regpack.RegpackError) as ctx:
            regpack.get_framework("hipaa")
        self.assertIn("hipaa", str(ctx.exception))

    def test_full_pack_assembles(self):
        pack = regpack.assemble("ndpc-2023", EVIDENCE)
        self.assertEqual(pack["status"], "DRAFT")
        self.assertEqual(pack["commits"], 0)
        self.assertEqual(pack["counts"]["requirements"], 4)

    def test_pack_deterministic(self):
        a = regpack.assemble("ndpc-2023", EVIDENCE)
        b = regpack.assemble("ndpc-2023",
                             dict(reversed(list(EVIDENCE.items()))))
        self.assertEqual(a["pack_digest"], b["pack_digest"])

    def test_uncovered_requirement_refuses_named(self):
        partial = dict(EVIDENCE)
        del partial["breach-notification"]
        with self.assertRaises(regpack.RegpackError) as ctx:
            regpack.assemble("ndpc-2023", partial)
        self.assertIn("breach-notification", str(ctx.exception))

    def test_empty_evidence_refuses_named(self):
        bad = dict(EVIDENCE, **{"consent-records": " "})
        with self.assertRaises(regpack.RegpackError) as ctx:
            regpack.assemble("ndpc-2023", bad)
        self.assertIn("consent-records", str(ctx.exception))

    def test_undeclared_evidence_refuses(self):
        extra = dict(EVIDENCE, **{"vibes": "apps/pwa/x.json"})
        with self.assertRaises(regpack.RegpackError) as ctx:
            regpack.assemble("ndpc-2023", extra)
        self.assertIn("vibes", str(ctx.exception))

    def test_verify_four_eyes(self):
        pack = regpack.assemble("ndpc-2023", EVIDENCE)
        with self.assertRaises(regpack.RegpackError):
            regpack.verify_pack(pack, preparer="a", reviewer="a")
        v = regpack.verify_pack(pack, preparer="a", reviewer="b")
        self.assertFalse(v["overridden"])

    def test_census(self):
        c = regpack.census()
        self.assertEqual(c["framework_count"], 3)
        self.assertEqual(c["requirement_count"], 8)
        self.assertFalse(any(c["posture"].values()))


if __name__ == "__main__":
    unittest.main()
