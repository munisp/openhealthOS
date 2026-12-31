"""Tests for schemagate — schema-scan to approved-map rail
(ADR-0130)."""

import unittest

import schemagate
from schemagate import SchemaError


COLS = ["patient_id", "encounter_day", "diagnosis_code",
        "discharge_day", "free_text_note"]


class TestRegistry(unittest.TestCase):
    def test_sources_are_closed_data(self):
        self.assertEqual(sorted(schemagate.FIELD_SOURCES),
                         ["clarity-extract", "csv-admit",
                          "fhir-ips"])

    def test_unknown_source_refuses_naming_candidates(self):
        with self.assertRaises(SchemaError) as ctx:
            schemagate.get_source("epic-proprietary")
        self.assertIn("clarity-extract", str(ctx.exception))

    def test_bool_and_prose_refuse(self):
        for bad in (True, "", "   "):
            with self.assertRaises(SchemaError):
                schemagate.get_source(bad)

    def test_unratified_refuses_four_eyes(self):
        reg = {"x": {"name": "x", "target_fields": ("a",),
                     "ratified_by": ("one",)}}
        with self.assertRaises(SchemaError) as ctx:
            schemagate.get_source("x", registry=reg)
        self.assertIn("four eyes", str(ctx.exception))


class TestScan(unittest.TestCase):
    def test_scan_proposes_never_applies(self):
        s = schemagate.scan_schema("clarity-extract", COLS)
        self.assertEqual(s["status"], "DRAFT")
        self.assertIs(s["applied"], False)
        self.assertEqual(s["proposed_count"], 4)
        self.assertEqual(s["unmapped_count"], 1)

    def test_unmapped_columns_named(self):
        s = schemagate.scan_schema("clarity-extract", COLS)
        unm = [p for p in s["proposals"]
               if p["status"] == "UNMAPPED"]
        self.assertEqual(unm[0]["column"], "free_text_note")
        self.assertIs(unm[0]["maps_to"], None)

    def test_empty_columns_is_absence(self):
        with self.assertRaises(SchemaError):
            schemagate.scan_schema("clarity-extract", [])

    def test_prose_columns_refuse(self):
        with self.assertRaises(SchemaError):
            schemagate.scan_schema("clarity-extract", "the header")


class TestApprove(unittest.TestCase):
    def _scan(self):
        return schemagate.scan_schema("clarity-extract", COLS)

    def test_unapproved_columns_named(self):
        m = schemagate.approve_map(
            self._scan(),
            approvals=["patient_id", "encounter_day",
                       "diagnosis_code", "free_text_note"],
            by="sch-sade")
        self.assertEqual(m["unapproved"], ["discharge_day"])
        self.assertIn("patient_id", m["mapping"])
        self.assertNotIn("discharge_day", m["mapping"])

    def test_approval_of_unobserved_column_refuses(self):
        with self.assertRaises(SchemaError) as ctx:
            schemagate.approve_map(self._scan(),
                                   approvals=["ghost_col"],
                                   by="sch-sade")
        self.assertIn("ghost_col", str(ctx.exception))

    def test_prose_approvals_refuse(self):
        with self.assertRaises(SchemaError):
            schemagate.approve_map(self._scan(), approvals="all",
                                   by="sch-sade")

    def test_draft_required(self):
        with self.assertRaises(SchemaError):
            schemagate.approve_map({"status": "APPLIED"},
                                   approvals=[], by="sch-sade")


class TestApply(unittest.TestCase):
    def _approved(self, approvals):
        scan = schemagate.scan_schema("clarity-extract", COLS)
        return schemagate.approve_map(scan, approvals=approvals,
                                      by="sch-sade")

    def test_map_with_unapproved_refuses_naming_them(self):
        m = self._approved(["patient_id", "encounter_day"])
        with self.assertRaises(SchemaError) as ctx:
            schemagate.apply_map(m, {"patient_id": "P1"})
        msg = str(ctx.exception)
        self.assertIn("UNAPPROVED", msg)
        self.assertIn("diagnosis_code", msg)

    def test_apply_maps_only_approved(self):
        m = self._approved(["patient_id", "encounter_day",
                            "diagnosis_code", "discharge_day",
                            "free_text_note"])
        # free_text_note was UNMAPPED in the scan — approving an
        # unmapped column is meaningless; it is not in mapping.
        self.assertNotIn("free_text_note", m["mapping"])
        row = {"patient_id": "P1", "encounter_day": 100,
               "diagnosis_code": "O80", "discharge_day": 102,
               "free_text_note": "doing well"}
        out = schemagate.apply_map(m, row)
        self.assertEqual(out["mapped"]["diagnosis_code"], "O80")
        self.assertEqual(out["passthrough_named"],
                         ["free_text_note"])

    def test_absent_approved_field_refuses(self):
        m = self._approved(["patient_id", "encounter_day",
                            "diagnosis_code", "discharge_day",
                            "free_text_note"])
        with self.assertRaises(SchemaError) as ctx:
            schemagate.apply_map(m, {"patient_id": "P1"})
        self.assertIn("ABSENT", str(ctx.exception))

    def test_draft_map_refuses_to_apply(self):
        scan = schemagate.scan_schema("clarity-extract", COLS)
        with self.assertRaises(SchemaError):
            schemagate.apply_map(scan, {"patient_id": "P1"})


class TestFourEyes(unittest.TestCase):
    def test_self_audit_refuses(self):
        with self.assertRaises(SchemaError) as ctx:
            schemagate.verify_map(
                "clarity-extract", COLS,
                approvals=["patient_id"], reporter="sch-sade",
                auditor="sch-sade")
        self.assertIn("four eyes", str(ctx.exception))

    def test_overridden_always_false(self):
        v = schemagate.verify_map(
            "clarity-extract", COLS,
            approvals=["patient_id"], reporter="sch-sade",
            auditor="sch-tunde")
        self.assertIs(v["overridden"], False)


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = schemagate.census()
        self.assertEqual(c["version"], "1.0.0")
        self.assertEqual(c["source_count"], 3)
        self.assertEqual(len(c["posture"]), 7)
        self.assertTrue(all(v is False
                            for v in c["posture"].values()))
        self.assertEqual(c["adopters"],
                         ["packages/datasetforge"])
        self.assertEqual(c["adopted_from_birth"],
                         "wave 66 (ADR-0130)")


if __name__ == "__main__":
    unittest.main()
