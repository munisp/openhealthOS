"""Tests for the docxport clean-room document bridge (ADR-0095)."""

from __future__ import annotations

import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import docxport  # noqa: E402
import csvpath  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
import demo_docxport  # noqa: E402

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32
NOISE = b"definitely not a document at all"


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(docxport.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("python-docx", docxport.REFUSED_DEPENDENCY)
        self.assertIn("dependency purity", docxport.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", docxport.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", docxport.REFUSED_DEPENDENCY)

    def test_legacy_formats_stated(self):
        self.assertIn("OLE2", docxport.LEGACY_FORMATS)
        self.assertIn(".rtf", docxport.LEGACY_FORMATS)
        self.assertIn("operator", docxport.LEGACY_FORMATS)

    def test_paragraphs_never_extracted_pinned_as_data(self):
        self.assertFalse(docxport.EXTRACTS_PARAGRAPHS)

    def test_merges_never_flattened_pinned_as_data(self):
        self.assertFalse(docxport.FLATTENS_MERGES)

    def test_stdlib_only(self):
        self.assertIsNone(sys.modules.get("docx"))
        self.assertIsNone(sys.modules.get("docxport.docx"))


class TestOpenFailClosed(unittest.TestCase):
    def test_str_input_refused(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate("not-bytes", "facility-import")
        self.assertIn("BYTES", str(ctx.exception))
        self.assertIn("csvpath", str(ctx.exception))

    def test_ole2_refused_naming_doctrine(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(OLE2, "facility-import")
        self.assertIn("OLE2", str(ctx.exception))
        self.assertIn("operator converts upstream",
                      str(ctx.exception))

    def test_non_zip_refused(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(NOISE, "facility-import")
        self.assertIn("no ZIP signature", str(ctx.exception))

    def test_corrupt_zip_refused_never_crash(self):
        corrupt = b"PK\x03\x04" + b"\x00" * 16
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(corrupt, "facility-import")
        self.assertIn("corrupt ZIP container", str(ctx.exception))

    def test_zip_without_document_part_refused(self):
        import io
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml",
                        "<Types xmlns=\"x\"></Types>")
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(buf.getvalue(), "facility-import")
        self.assertIn("word/document.xml", str(ctx.exception))


class TestTableDeclaration(unittest.TestCase):
    def test_multi_table_refuses_without_declaration(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["two_tables"],
                              "facility-import")
        self.assertIn("table 0", str(ctx.exception))
        self.assertIn("table 1", str(ctx.exception))
        self.assertIn("never guessed", str(ctx.exception))

    def test_declared_table_passes(self):
        report = docxport.validate(demo_docxport.FIXTURES["two_tables"],
                                   "facility-import", table=1)
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["source"]["table"], 1)
        self.assertEqual(report["source"]["table_selection"], "declared")

    def test_declared_table_absent_refused_naming_inventory(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["two_tables"],
                              "facility-import", table=7)
        self.assertIn("declared table 7 absent", str(ctx.exception))
        self.assertIn("table 0", str(ctx.exception))
        self.assertIn("table 1", str(ctx.exception))

    def test_non_integer_table_refused(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["facility_ok"],
                              "facility-import", table="Facilities")
        self.assertIn("not an integer index", str(ctx.exception))

    def test_single_table_implicit_stated(self):
        report = docxport.validate(demo_docxport.FIXTURES["facility_ok"],
                                   "facility-import")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(
            report["source"]["table_selection"],
            "implicit (single-table document, stated)")

    def test_zero_tables_refused_naming_prose_count(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["prose_only"],
                              "facility-import")
        self.assertIn("zero tables", str(ctx.exception))
        self.assertIn("2 prose paragraphs stated", str(ctx.exception))
        self.assertIn("prose is never data", str(ctx.exception))

    def test_table_inventory_read_never_guessed(self):
        document = docxport.read_document(
            demo_docxport.FIXTURES["two_tables"])
        self.assertEqual(len(document["tables"]), 2)
        self.assertEqual(document["tables"][0],
                         demo_docxport.MANIFEST_ROWS)
        self.assertEqual(document["tables"][1],
                         demo_docxport.FACILITY_OK_ROWS)


class TestMergePosture(unittest.TestCase):
    def test_gridspan_refused_naming_row(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["merged_span"],
                              "facility-import")
        self.assertIn("gridSpan", str(ctx.exception))
        self.assertIn("row 2", str(ctx.exception))
        self.assertIn("operator unmerges upstream", str(ctx.exception))

    def test_vmerge_refused_naming_row(self):
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(demo_docxport.FIXTURES["merged_vmerge"],
                              "facility-import")
        self.assertIn("vMerge", str(ctx.exception))
        self.assertIn("row 3", str(ctx.exception))
        self.assertIn("layout, not data", str(ctx.exception))

    def test_nested_table_refused(self):
        nested_rows = [
            demo_docxport.FACILITY_HEADER,
            ["F-001", ("nested", "Wuse District Hospital"), "Wuse",
             "Federal Capital Territory", "9.0563", "7.4985", "120"],
        ]
        fixture = demo_docxport.build_document([("tbl", nested_rows)])
        with self.assertRaises(docxport.DocxRefusal) as ctx:
            docxport.validate(fixture, "facility-import")
        self.assertIn("nested table", str(ctx.exception))
        self.assertIn("operator flattens upstream", str(ctx.exception))


class TestProsePosture(unittest.TestCase):
    def test_prose_counted_never_rows(self):
        report = docxport.validate(
            demo_docxport.FIXTURES["prose_document"], "facility-import")
        self.assertEqual(report["source"]["prose_paragraphs"], 2)
        self.assertFalse(report["source"]["paragraphs_extracted"])
        self.assertEqual(report["rows"], 3)

    def test_row_judgement_matches_table_only_document(self):
        prose = docxport.validate(
            demo_docxport.FIXTURES["prose_document"], "facility-import")
        clean = docxport.validate(
            demo_docxport.FIXTURES["facility_ok"], "facility-import")
        core = lambda r: {k: v for k, v in r.items() if k != "source"}
        self.assertEqual(csvpath.validate_digest(core(prose)),
                         csvpath.validate_digest(core(clean)))

    def test_prose_source_stated_in_report(self):
        report = docxport.validate(
            demo_docxport.FIXTURES["prose_document"], "facility-import")
        self.assertIn("prose is never data",
                      report["source"]["paragraphs_stated"])
        self.assertFalse(report["source"]["merges_flattened"])


class TestDeterminismAndSeam(unittest.TestCase):
    def test_fixture_bytes_deterministic(self):
        a = demo_docxport.build_document(
            [("tbl", demo_docxport.FACILITY_OK_ROWS)])
        b = demo_docxport.build_document(
            [("tbl", demo_docxport.FACILITY_OK_ROWS)])
        self.assertEqual(a, b)

    def test_fixture_zip_entries_sorted_fixed_dates(self):
        with zipfile.ZipFile(
                __import__("io").BytesIO(
                    demo_docxport.FIXTURES["facility_ok"])) as zf:
            names = [i.filename for i in zf.infolist()]
            self.assertEqual(names, sorted(names))
            for info in zf.infolist():
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))

    def test_two_validations_same_digest(self):
        a = docxport.validate(demo_docxport.FIXTURES["facility_ok"],
                              "facility-import")
        b = docxport.validate(demo_docxport.FIXTURES["facility_ok"],
                              "facility-import")
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_report_extends_csvpath_report_with_source(self):
        report = docxport.validate(demo_docxport.FIXTURES["facility_ok"],
                                   "facility-import")
        self.assertEqual(report["source"]["format"], "docx")
        self.assertEqual(report["source"]["adapter"], "stdlib-cleanroom")
        self.assertIn("ruleset", report)
        self.assertIn("violations", report)
        self.assertIn("violation_count", report)

    def test_census_shape(self):
        census = docxport.census()
        self.assertEqual(census["adapter"], "stdlib-cleanroom")
        self.assertEqual(census["version"], docxport.__version__)
        self.assertFalse(census["extracts_paragraphs"])
        self.assertFalse(census["flattens_merges"])
        self.assertIn("python-docx", census["refused_dependency"])


class TestViolationsThroughThePinnedContract(unittest.TestCase):
    def test_dirty_table_violations_named(self):
        report = docxport.validate(
            demo_docxport.FIXTURES["facility_dirty"], "facility-import")
        self.assertEqual(report["verdict"], "fail")
        for viol in report["violations"]:
            self.assertIsInstance(viol["row"], int)
            self.assertTrue(viol["column"])
            self.assertTrue(viol["rule"])
            self.assertTrue(viol["reason"])

    def test_quoted_separator_refusal_surfaces_from_document(self):
        report = docxport.validate(
            demo_docxport.FIXTURES["facility_dirty"], "facility-import")
        reasons = " ".join(v["reason"] for v in report["violations"])
        self.assertIn("thousands-separator coercion refused", reasons)

    def test_date_serial_passes_through_named_never_converted(self):
        # Serial dates belong to a date-ruled ruleset; use claims-batch
        # where a serial number fails the ISO rule NAMED.
        claims_rows = [
            ["claim_id", "member_id", "scheme", "service_date",
             "tariff_kobo", "facility_id"],
            ["C-001", "M-001", "NHIA", "46214", "150000", "F-001"],
        ]
        fixture = demo_docxport.build_document([("tbl", claims_rows)])
        report = docxport.validate(fixture, "claims-batch")
        date_viol = [v for v in report["violations"]
                     if v["column"] == "service_date"]
        self.assertEqual(len(date_viol), 1)
        self.assertEqual(date_viol[0]["rule"], "date")
        self.assertIn("not ISO YYYY-MM-DD", date_viol[0]["reason"])


if __name__ == "__main__":
    unittest.main()
