"""Tests for the dhisgate rail (ADR-0147)."""

import unittest

import dhisgate

RECORDS = [{"indicator": "tb-cases-notified", "count": 14},
           {"indicator": "anc-1st-contact", "count": 42}]


class TestRegistry(unittest.TestCase):
    def test_org_units_closed_four_eyes(self):
        ou = dhisgate.get_org_unit("lagos-phc-001")
        self.assertEqual(ou["uid"], "OU-LAS-PHC001")
        with self.assertRaises(dhisgate.DhisError) as ctx:
            dhisgate.get_org_unit("abuja-phc-999")
        self.assertIn("abuja-phc-999", str(ctx.exception))

    def test_data_elements_closed_four_eyes(self):
        de = dhisgate.get_data_element("anc-1st-contact")
        self.assertEqual(de["uid"], "DE-ANC-001")
        with self.assertRaises(dhisgate.DhisError):
            dhisgate.get_data_element(True)

    def test_period_is_pinned_data(self):
        for bad in ("2026-01", "latest", 202601, True, "202613"):
            with self.assertRaises(dhisgate.DhisError):
                dhisgate.export(RECORDS, bad, "lagos-phc-001")


class TestExport(unittest.TestCase):
    def test_export_maps_and_sorts(self):
        out = dhisgate.export(RECORDS, "202601", "lagos-phc-001")
        rows = out["dataValueSet"]
        self.assertEqual(len(rows), 2)
        keys = [(r["dataElement"], r["orgUnit"], r["period"])
                for r in rows]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(rows[0]["dataElement"], "DE-ANC-001")
        self.assertEqual(rows[1]["value"], 14)

    def test_export_deterministic_across_order(self):
        a = dhisgate.export(RECORDS, "202601", "lagos-phc-001")
        b = dhisgate.export(list(reversed(RECORDS)), "202601",
                            "lagos-phc-001")
        self.assertEqual(a["export_digest"], b["export_digest"])

    def test_unmapped_indicator_refuses_named(self):
        with self.assertRaises(dhisgate.DhisError) as ctx:
            dhisgate.export([{"indicator": "vibes", "count": 1}],
                            "202601", "lagos-phc-001")
        self.assertIn("vibes", str(ctx.exception))

    def test_bad_count_refuses(self):
        with self.assertRaises(dhisgate.DhisError):
            dhisgate.export([{"indicator": "anc-1st-contact",
                              "count": True}], "202601",
                            "lagos-phc-001")

    def test_empty_records_refuse(self):
        with self.assertRaises(dhisgate.DhisError):
            dhisgate.export([], "202601", "lagos-phc-001")


class TestVerifyAndCensus(unittest.TestCase):
    def test_verify_four_eyes(self):
        out = dhisgate.export(RECORDS, "202601", "lagos-phc-001")
        with self.assertRaises(dhisgate.DhisError):
            dhisgate.verify_export(out, reporter="a", auditor="a")
        v = dhisgate.verify_export(out, reporter="a", auditor="b")
        self.assertFalse(v["overridden"])

    def test_census(self):
        c = dhisgate.census()
        self.assertEqual(c["org_unit_count"], 3)
        self.assertEqual(c["data_element_count"], 4)
        self.assertFalse(any(c["posture"].values()))
        self.assertEqual(c["adopter_count"], 1)


if __name__ == "__main__":
    unittest.main()
