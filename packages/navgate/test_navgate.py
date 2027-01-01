"""Tests for navgate — navigation-governance rail (ADR-0157)."""

import unittest

import navgate

LINKS = ["tasks", "patients", "encounters", "sync",
         "traveler", "telemed", "radiology"]


class TestRegistry(unittest.TestCase):
    def test_get_route(self):
        r = navgate.get_route("hub")
        self.assertEqual(r["page"], "apps/pwa/hub.html")

    def test_unknown_refuses_named(self):
        with self.assertRaises(navgate.NavError) as ctx:
            navgate.get_route("narnia")
        self.assertIn("narnia", str(ctx.exception))

    def test_all_ratified_four_eyes(self):
        for r in navgate.ROUTES:
            self.assertEqual(
                len(navgate.get_route(r)["ratified_by"]), 2)


class TestAudit(unittest.TestCase):
    def test_all_reachable(self):
        res = navgate.audit_links(LINKS)
        self.assertEqual(res["status"], "REACHABLE")
        self.assertEqual(res["unreachable"], [])

    def test_orphan_refuses_named(self):
        with self.assertRaises(navgate.NavError) as ctx:
            navgate.audit_links(LINKS + ["narnia"])
        self.assertIn("narnia", str(ctx.exception))

    def test_unreachable_named(self):
        res = navgate.audit_links(
            [l for l in LINKS if l != "telemed"])
        self.assertEqual(res["status"], "GAPPED")
        self.assertEqual(res["unreachable"], ["telemed"])

    def test_hub_exempt_from_link_requirement(self):
        res = navgate.audit_links(LINKS)
        self.assertNotIn("hub", res["unreachable"])

    def test_prose_links_refuse(self):
        with self.assertRaises(navgate.NavError):
            navgate.audit_links("tasks")

    def test_census(self):
        c = navgate.census()
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["route_count"], 8)
        self.assertEqual(c["hub"], "hub")


if __name__ == "__main__":
    unittest.main()
