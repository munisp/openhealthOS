"""Tests for the csvpath clean-room validation port (ADR-0092)."""

from __future__ import annotations

import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import csvpath  # noqa: E402
from inferlock import ArtifactRegistry, InferlockError  # noqa: E402

VALID = (
    "facility_id,name,lga,state,latitude,longitude,beds\n"
    "F-001,Wuse District Hospital,Wuse,Federal Capital Territory,"
    "9.0563,7.4985,120\n"
    "F-002,Lagos Island Clinic,Lagos Island,Lagos,6.4541,3.3947,45\n"
)


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(csvpath.ADAPTER, "stdlib-cleanroom")

    def test_refused_library_stated(self):
        self.assertIn("LGPL", csvpath.REFUSED_LIBRARY)
        self.assertIn("refused", csvpath.REFUSED_LIBRARY)
        self.assertIn("never embedded", csvpath.REFUSED_LIBRARY)

    def test_stdlib_only(self):
        self.assertNotIn("csvpath", sys.modules.get("csvpath_lgpl", {}))


class TestRuleVocabulary(unittest.TestCase):
    def test_kinds_closed_and_count(self):
        self.assertEqual(len(csvpath.KINDS), 10)
        for kind in ("present", "not_empty", "integer", "decimal", "date",
                     "datetime", "enum", "regex", "range", "unique"):
            self.assertIn(kind, csvpath.KINDS)

    def test_all_ruleset_kinds_known(self):
        for ruleset in csvpath.RULESETS.values():
            for column in ruleset["columns"]:
                for rule in column["kinds"]:
                    self.assertIn(rule["kind"], csvpath.KINDS)


class TestRegistryHygiene(unittest.TestCase):
    def test_ten_rulesets_pinned(self):
        self.assertEqual(len(csvpath.RULESETS), 10)
        self.assertEqual(sorted(csvpath.RULESETS.keys()),
                         ["acroform-fields-v1", "chw-roster",
                          "claims-batch", "dicom-tags-v1",
                          "facility-import", "graph-edges", "graph-nodes",
                          "hl7-fields-v1", "psp-settlement-csv-v1",
                          "slide-indicators-v1"])

    def test_digests_64_lowercase_hex(self):
        for digest in csvpath.RULESET_DIGESTS.values():
            self.assertTrue(re.match(r"^[0-9a-f]{64}$", digest))

    def test_required_columns_subset_of_columns(self):
        for ruleset in csvpath.RULESETS.values():
            names = [c["name"] for c in ruleset["columns"]]
            self.assertEqual(len(names), len(set(names)))
            self.assertTrue(any(
                rule["kind"] == "present"
                for c in ruleset["columns"] for rule in c["kinds"]))

    def test_enum_values_are_data(self):
        states = csvpath.NG_STATES
        self.assertEqual(len(states), 37)  # 36 states + FCT
        facility = csvpath.RULESETS["facility-import"]
        state_col = next(c for c in facility["columns"]
                         if c["name"] == "state")
        enum_rule = next(r for r in state_col["kinds"]
                         if r["kind"] == "enum")
        self.assertEqual(enum_rule["values"], list(states))


class TestValidationValid(unittest.TestCase):
    def test_valid_file_passes(self):
        report = csvpath.validate(VALID, "facility-import")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["rows"], 2)
        self.assertEqual(report["violation_count"], 0)
        self.assertEqual(report["ruleset"]["sha256"],
                         csvpath.RULESET_DIGESTS["facility-import"])

    def test_digest_deterministic(self):
        a = csvpath.validate(VALID, "facility-import")
        b = csvpath.validate(VALID, "facility-import")
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_bom_accepted_and_stated(self):
        report = csvpath.validate(
            b"\xef\xbb\xbf" + VALID.encode("utf-8"), "facility-import")
        self.assertEqual(report["verdict"], "pass")
        self.assertTrue(report["encoding"]["bom"])

    def test_blank_rows_counted_stated(self):
        report = csvpath.validate(VALID + "\n\n", "facility-import")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["blank_rows"], 2)


class TestViolations(unittest.TestCase):
    def test_absence_is_not_a_value(self):
        text = VALID.replace("Lagos Island,", ",")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["rule"] == "not_empty")
        self.assertEqual(viol["column"], "lga")
        self.assertEqual(viol["row"], 3)
        self.assertIn("absence is not a value", viol["reason"])

    def test_thousands_separator_refused_named(self):
        text = VALID.replace("7.4985,120", "7.4985,\"1,450\"")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["column"] == "beds" and v["rule"] == "integer")
        self.assertIn("thousands-separator coercion refused",
                      viol["reason"])

    def test_width_shift_named_cell_checks_skipped(self):
        text = VALID.replace("7.4985,120", "7.4985,1,450")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["rule"] == "width")
        self.assertEqual(viol["row"], 2)
        self.assertIn("row width 8 != header width 7", viol["reason"])
        self.assertIn("cell checks skipped", viol["reason"])

    def test_decimal_as_integer_truncation_refused(self):
        text = VALID.replace(",120\n", ",120.0\n")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["column"] == "beds" and v["rule"] == "integer")
        self.assertIn("truncation refused", viol["reason"])

    def test_slash_date_guessing_refused(self):
        claims = (
            "claim_id,member_id,scheme,service_date,tariff_kobo,"
            "facility_id\nC-1,M-1,NHIA,14/03/2026,100,F-001\n"
        )
        report = csvpath.validate(claims, "claims-batch")
        viol = next(v for v in report["violations"] if v["rule"] == "date")
        self.assertIn("guessing refused", viol["reason"])

    def test_range_named(self):
        text = VALID.replace("3.3947", "181.2")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["column"] == "longitude" and v["rule"] == "range")
        self.assertIn("outside range", viol["reason"])

    def test_unique_names_first_row(self):
        text = VALID.replace("F-002", "F-001")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["rule"] == "unique")
        self.assertEqual(viol["row"], 3)
        self.assertIn("first seen at row 2", viol["reason"])

    def test_enum_violation_named(self):
        text = VALID.replace("Lagos,", "Atlantis,")
        report = csvpath.validate(text, "facility-import")
        viol = next(v for v in report["violations"]
                    if v["column"] == "state" and v["rule"] == "enum")
        self.assertEqual(viol["value_preview"], "Atlantis")
        self.assertIn("enum", viol["reason"])

    def test_preview_truncated_never_whole_cell(self):
        long_value = "x" * 100
        text = VALID.replace("Lagos Island", long_value)
        report = csvpath.validate(text, "facility-import")
        for viol in report["violations"]:
            self.assertLessEqual(len(viol["value_preview"]), 41)


class TestHeaderContract(unittest.TestCase):
    def test_missing_column_fails_named(self):
        text = VALID.replace(",beds\n", "\n").replace(",120", "").replace(
            ",45", "")
        report = csvpath.validate(text, "facility-import")
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["header"]["missing"], ["beds"])
        viol = next(v for v in report["violations"]
                    if v["column"] == "beds")
        self.assertEqual(viol["row"], 0)

    def test_extra_column_refused_when_disallowed(self):
        text = VALID.replace("beds\n", "beds,comment\n").replace(
            "120\n", "120,ok\n").replace("45\n", "45,ok\n")
        report = csvpath.validate(text, "facility-import")
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["header"]["extra"], ["comment"])

    def test_extra_column_allowed_where_stated(self):
        chw = (
            "chw_id,full_name,phone,lga,state,training_date,grade\n"
            "CHW-1,Amina Bello,08031234567,Fagge,Kano,2026-11-15,B\n"
        )
        report = csvpath.validate(chw, "chw-roster")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["header"]["extra"], ["grade"])
        self.assertTrue(report["header"]["extra_allowed"])

    def test_duplicate_header_refused(self):
        text = VALID.replace("name,lga", "name,name")
        report = csvpath.validate(text, "facility-import")
        self.assertEqual(report["verdict"], "fail")
        self.assertIn("name", report["header"]["duplicates"])


class TestRefusals(unittest.TestCase):
    def test_unknown_ruleset_refused(self):
        with self.assertRaises(csvpath.CsvRefusal) as ctx:
            csvpath.validate(VALID, "no-such-ruleset")
        self.assertIn("closed data", str(ctx.exception))

    def test_unknown_kind_refused(self):
        bogus = {"version": "0.0.0", "description": "test",
                 "delimiter": ",", "encoding": "utf-8", "allow_extra": False,
                 "columns": [{"name": "x",
                              "kinds": [{"kind": "levenshtein"}]}]}
        csvpath.RULESETS["__test_bogus__"] = bogus
        try:
            with self.assertRaises(csvpath.CsvRefusal) as ctx:
                csvpath.validate("x\n1\n", "__test_bogus__")
            self.assertIn("levenshtein", str(ctx.exception))
            self.assertIn("fail-closed", str(ctx.exception))
        finally:
            csvpath.RULESETS.pop("__test_bogus__", None)

    def test_utf16_refused_names_doctrine(self):
        with self.assertRaises(csvpath.CsvRefusal) as ctx:
            csvpath.validate(VALID.encode("utf-16"), "facility-import")
        message = str(ctx.exception)
        self.assertIn("utf-16 BOM", message)
        self.assertIn("never guessed", message)
        self.assertIn("operator converts upstream", message)

    def test_decode_failure_refused(self):
        bad = b"\x80\xfe binary noise\n"
        with self.assertRaises(csvpath.CsvRefusal) as ctx:
            csvpath.validate(bad, "facility-import")
        self.assertIn("decode failure", str(ctx.exception))


class TestWave29Rulesets(unittest.TestCase):
    """Estate-owned rulesets added in wave 29 (ADR-0093)."""

    def test_psp_settlement_ruleset_passes_reference_sample(self):
        report = csvpath.validate(
            b"payer,amount_minor,currency,ref\n"
            b"Pax-0001,1200000,NGN,PSP-111\n",
            "psp-settlement-csv-v1")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["rows"], 1)

    def test_psp_settlement_non_integer_amount_named(self):
        report = csvpath.validate(
            b"payer,amount_minor,currency,ref\nPax-1,abc,NGN,r1\n",
            "psp-settlement-csv-v1")
        self.assertEqual(report["verdict"], "fail")
        viol = next(v for v in report["violations"]
                    if v["rule"] == "integer")
        self.assertEqual(viol["column"], "amount_minor")
        self.assertEqual(viol["row"], 2)

    def test_psp_settlement_extra_column_refused(self):
        report = csvpath.validate(
            b"payer,amount_minor,currency,ref,note\nPax,5,NGN,r1,x\n",
            "psp-settlement-csv-v1")
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["header"]["extra"], ["note"])

    def test_graph_rulesets_pass_bridge_shape(self):
        nodes = "amount,id,label\n100,C-1,Claim\n"
        edges = "dst,src,type\nF-1,C-1,FILED_BY\n"
        self.assertEqual(csvpath.validate(nodes, "graph-nodes")
                         ["verdict"], "pass")
        self.assertEqual(csvpath.validate(edges, "graph-edges")
                         ["verdict"], "pass")

    def test_graph_ruleset_absent_id_named(self):
        report = csvpath.validate(b"id,label\n,Facility\n", "graph-nodes")
        self.assertEqual(report["verdict"], "fail")
        viol = report["violations"][0]
        self.assertEqual(viol["column"], "id")
        self.assertEqual(viol["rule"], "not_empty")


class TestDigestPinning(unittest.TestCase):
    def setUp(self):
        self.reg = ArtifactRegistry()
        csvpath.register_artifacts(self.reg)

    def test_pin_matches(self):
        artifact = self.reg.get("csvpath-ruleset-facility-import", "1.0.0")
        self.assertEqual(artifact["sha256"],
                         csvpath.RULESET_DIGESTS["facility-import"])
        self.assertEqual(artifact["fmt"], "ruleset")

    def test_all_rulesets_registered(self):
        for name in csvpath.RULESETS:
            artifact = self.reg.get("csvpath-ruleset-%s" % name, "1.0.0")
            self.assertEqual(artifact["sha256"],
                             csvpath.RULESET_DIGESTS[name])

    def test_uppercase_digest_refused(self):
        with self.assertRaises(InferlockError):
            self.reg.register(
                "csvpath-ruleset-upper", version="1.0.0", fmt="ruleset",
                sha256=csvpath.RULESET_DIGESTS["claims-batch"].upper(),
                size_bytes=1, licence_class="compose-only",
                evidence_ref="test")

    def test_unknown_fmt_refused(self):
        with self.assertRaises(InferlockError):
            self.reg.register(
                "csvpath-ruleset-xsd", version="1.0.0", fmt="xsd",
                sha256=csvpath.RULESET_DIGESTS["claims-batch"],
                size_bytes=1, licence_class="compose-only",
                evidence_ref="test")

    def test_edit_moves_pin(self):
        modified = dict(csvpath.RULESETS["facility-import"],
                        description="edited")
        self.assertNotEqual(
            csvpath._canon(dict(modified, name="facility-import")),
            csvpath.RULESET_DIGESTS["facility-import"])


class TestCensus(unittest.TestCase):
    def test_census_shape(self):
        c = csvpath.census()
        self.assertEqual(c["adapter"], "stdlib-cleanroom")
        self.assertEqual(c["kind_count"], 10)
        self.assertEqual(c["ruleset_count"], 10)
        self.assertEqual(len(c["digests"]), 10)

    def test_adoption_census_complete(self):
        c = csvpath.census()
        adoption = c["adoption"]
        self.assertEqual(len(adoption["sites"]), 10)
        self.assertEqual(adoption["adopted_count"], 10)
        self.assertIn("stated", adoption["remainder"])
        self.assertIn("ADR-0099", adoption["remainder"])
        paths = [site["path"] for site in adoption["sites"]]
        self.assertIn("packages/xlsxport/xlsxport.py", paths)
        self.assertIn("packages/docxport/docxport.py", paths)
        self.assertIn("packages/pdfport/pdfport.py", paths)
        self.assertIn("packages/pptxport/pptxport.py", paths)
        self.assertIn("packages/dicomport/dicomport.py", paths)
        self.assertIn("packages/hl7port/hl7port.py", paths)
        for site in adoption["sites"]:
            self.assertTrue(site["adopted"])
            self.assertTrue(site["path"])
            self.assertTrue(site["via"])


if __name__ == "__main__":
    unittest.main()
