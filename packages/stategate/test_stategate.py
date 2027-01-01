"""Tests for stategate — surface-state governance (ADR-0158)."""

import unittest

import stategate


class TestRegistry(unittest.TestCase):
    def test_get_surface(self):
        s = stategate.get_surface("hub")
        self.assertEqual(sorted(s["states"]),
                         ["empty", "error", "loading",
                          "offline"])

    def test_unknown_refuses_named(self):
        with self.assertRaises(stategate.StateError) as ctx:
            stategate.get_surface("narnia")
        self.assertIn("narnia", str(ctx.exception))

    def test_all_ratified_four_eyes(self):
        for s in stategate.SURFACE_STATES:
            self.assertEqual(
                len(stategate.get_surface(s)["ratified_by"]),
                2)


class TestAudit(unittest.TestCase):
    def test_covered(self):
        res = stategate.audit_surface("hub")
        self.assertEqual(res["status"], "COVERED")
        self.assertEqual(res["missing"], [])

    def test_gap_named(self):
        res = stategate.audit_surface("traveler")
        self.assertEqual(res["status"], "GAPPED")
        self.assertEqual(res["missing"], ["offline"])

    def test_audit_all_names_gaps(self):
        rep = stategate.audit_all()
        self.assertEqual(rep["gapped_surfaces"], ["traveler"])
        self.assertEqual(rep["gap_names"],
                         {"traveler": ["offline"]})

    def test_census(self):
        c = stategate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["state_count"], 4)
        self.assertEqual(c["surface_count"], 3)


if __name__ == "__main__":
    unittest.main()
