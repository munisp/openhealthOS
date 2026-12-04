"""Tests for the pdfport clean-room document bridge (ADR-0096)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import pdfport  # noqa: E402
import csvpath  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
import demo_pdfport  # noqa: E402

RULESET = "acroform-fields-v1"
NOISE = b"definitely not a document at all"


def _core_digest(report):
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(pdfport.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("pypdf", pdfport.REFUSED_DEPENDENCY)
        self.assertIn("pdfplumber", pdfport.REFUSED_DEPENDENCY)
        self.assertIn("dependency purity", pdfport.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", pdfport.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", pdfport.REFUSED_DEPENDENCY)

    def test_legacy_formats_stated(self):
        self.assertIn("operator decrypts", pdfport.LEGACY_FORMATS)
        self.assertIn("operator", pdfport.LEGACY_FORMATS)
        self.assertIn("OCRs", pdfport.LEGACY_FORMATS)

    def test_subset_pinned_as_data(self):
        self.assertIn("PDF 1.4", pdfport.SUBSET)
        self.assertIn("xref tables", pdfport.SUBSET)
        self.assertIn("AcroForm", pdfport.SUBSET)

    def test_text_runs_never_extracted_pinned_as_data(self):
        self.assertFalse(pdfport.EXTRACTS_TEXT_RUNS)

    def test_ocr_fallback_never_silent_pinned_as_data(self):
        self.assertFalse(pdfport.OCR_FALLBACK)


class TestOpenFailClosed(unittest.TestCase):
    def test_str_input_refused(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate("some text", RULESET)
        self.assertIn("reads document BYTES", str(ctx.exception))

    def test_non_pdf_refused(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(NOISE, RULESET)
        self.assertIn("no %PDF- signature", str(ctx.exception))

    def test_corrupt_tail_refused(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(demo_pdfport.FIXTURES["corrupt_tail"],
                             RULESET)
        self.assertIn("no startxref", str(ctx.exception))

    def test_encrypted_refused_naming_doctrine(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(demo_pdfport.FIXTURES["encrypted"], RULESET)
        self.assertIn("encrypted PDF", str(ctx.exception))
        self.assertIn("operator decrypts upstream", str(ctx.exception))

    def test_object_stream_refused_naming_doctrine(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(demo_pdfport.FIXTURES["object_stream"],
                             RULESET)
        self.assertIn("compressed object stream", str(ctx.exception))
        self.assertIn("operator converts upstream", str(ctx.exception))

    def test_unknown_filter_refused_naming_filter(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(demo_pdfport.FIXTURES["unknown_filter"],
                             RULESET)
        self.assertIn("LZWDecode", str(ctx.exception))
        self.assertIn("never silently skipped", str(ctx.exception))


class TestFormDeclaration(unittest.TestCase):
    def test_form_passes_with_declared_fields(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_ok"],
                                  RULESET)
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["source"]["fields"], 3)
        self.assertEqual(report["source"]["pages"], 1)

    def test_field_order_follows_declared_array_never_sorted(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_ok"],
                                  RULESET)
        self.assertEqual(report["source"]["field_order"],
                         "declared /Fields array order, never sorted")
        names = [name for name, _ in pdfport.read_document(
            demo_pdfport.FIXTURES["form_ok"])["fields"]]
        self.assertEqual(names, ["facility_id", "facility_name",
                                 "report_month"])

    def test_no_acroform_refused_naming_prose(self):
        fixture = demo_pdfport.build_pdf([
            (1, demo_pdfport._catalog(2)),
            (2, demo_pdfport._pages([3])),
            (3, demo_pdfport._page(2, 4)),
            (4, demo_pdfport._stream(b"BT\n(line one) Tj\nET\n"
                                     b"BT\n(line two) Tj\nET\n")),
        ])
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(fixture, RULESET)
        self.assertIn("zero AcroForm fields", str(ctx.exception))
        self.assertIn("prose is never data", str(ctx.exception))

    def test_scanned_refused_operator_ocr_upstream(self):
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(demo_pdfport.FIXTURES["scanned"], RULESET)
        self.assertIn("scanned PDF", str(ctx.exception))
        self.assertIn("operator OCRs upstream", str(ctx.exception))

    def test_nested_field_tree_refused(self):
        fixture = demo_pdfport.build_pdf([
            (1, demo_pdfport._catalog(2, 5)),
            (2, demo_pdfport._pages([3])),
            (3, demo_pdfport._page(2, 4)),
            (4, demo_pdfport._stream(b"BT\n(hello) Tj\nET\n")),
            (5, demo_pdfport._acroform([6])),
            (6, b"<< /T (parent) /Kids [7 0 R] >>"),
            (7, demo_pdfport._field(b"child", b"x")),
        ])
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(fixture, RULESET)
        self.assertIn("nested field tree at field 0", str(ctx.exception))
        self.assertIn("operator flattens upstream", str(ctx.exception))

    def test_unnamed_field_refused_absence_not_a_value(self):
        fixture = demo_pdfport.build_pdf([
            (1, demo_pdfport._catalog(2, 5)),
            (2, demo_pdfport._pages([3])),
            (3, demo_pdfport._page(2, 4)),
            (4, demo_pdfport._stream(b"BT\n(hello) Tj\nET\n")),
            (5, demo_pdfport._acroform([6])),
            (6, b"<< /V (F-001) >>"),
        ])
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(fixture, RULESET)
        self.assertIn("unnamed field at index 0", str(ctx.exception))
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_empty_fields_array_refused(self):
        fixture = demo_pdfport.build_pdf([
            (1, demo_pdfport._catalog(2, 5)),
            (2, demo_pdfport._pages([3])),
            (3, demo_pdfport._page(2, 4)),
            (4, demo_pdfport._stream(b"BT\n(hello) Tj\nET\n")),
            (5, b"<< /Fields [] >>"),
        ])
        with self.assertRaises(pdfport.PdfRefusal) as ctx:
            pdfport.validate(fixture, RULESET)
        self.assertIn("absence is not a value", str(ctx.exception))


class TestProsePosture(unittest.TestCase):
    def test_text_runs_counted_never_rows(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_prose"],
                                  RULESET)
        self.assertEqual(report["source"]["text_runs"], 5)
        self.assertEqual(report["rows"], 3)
        self.assertFalse(report["source"]["text_extracted"])
        self.assertIn("prose is never data",
                      report["source"]["text_stated"])

    def test_row_judgement_digest_identical_to_clean_form(self):
        prose = pdfport.validate(demo_pdfport.FIXTURES["form_prose"],
                                 RULESET)
        clean = pdfport.validate(demo_pdfport.FIXTURES["form_ok"],
                                 RULESET)
        self.assertEqual(_core_digest(prose), _core_digest(clean))
        diff = sorted(
            k for k in set(prose["source"]) | set(clean["source"])
            if prose["source"].get(k) != clean["source"].get(k))
        self.assertEqual(diff, ["text_runs"])


class TestAbsencePosture(unittest.TestCase):
    def test_absent_value_named_twice_never_filled(self):
        report = pdfport.validate(
            demo_pdfport.FIXTURES["absent_value"], RULESET)
        self.assertEqual(report["source"]["absent_fields"],
                         ["empty_field"])
        self.assertEqual(report["verdict"], "fail")
        absence = [v for v in report["violations"]
                   if v["rule"] == "not_empty"]
        self.assertEqual(len(absence), 1)
        self.assertIn("absence is not a value", absence[0]["reason"])
        self.assertIn("absence is not a value",
                      report["source"]["absence_stated"])


class TestDeterminismAndSeam(unittest.TestCase):
    def test_fixture_bytes_deterministic(self):
        a = demo_pdfport.build_pdf(
            demo_pdfport._form_objects(demo_pdfport.OK_FIELDS,
                                       [b"monthly report"]))
        b = demo_pdfport.build_pdf(
            demo_pdfport._form_objects(demo_pdfport.OK_FIELDS,
                                       [b"monthly report"]))
        self.assertEqual(a, b)
        self.assertEqual(a, demo_pdfport.FIXTURES["form_ok"])

    def test_two_validations_same_digest(self):
        a = pdfport.validate(demo_pdfport.FIXTURES["form_ok"], RULESET)
        b = pdfport.validate(demo_pdfport.FIXTURES["form_ok"], RULESET)
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_source_block_shape(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_ok"],
                                  RULESET)
        source = report["source"]
        self.assertEqual(source["format"], "pdf")
        self.assertEqual(source["adapter"], "stdlib-cleanroom")
        self.assertEqual(source["pdf_version"], "1.4")
        self.assertEqual(source["pages"], 1)
        self.assertEqual(source["fields"], 3)
        self.assertEqual(source["absent_fields"], [])
        self.assertEqual(source["text_runs"], 1)
        self.assertFalse(source["text_extracted"])
        self.assertFalse(source["ocr_fallback"])
        self.assertIn("PDF 1.4", source["subset"])

    def test_census_shape(self):
        census = pdfport.census()
        self.assertEqual(census["adapter"], "stdlib-cleanroom")
        self.assertEqual(census["version"], "1.0.0")
        self.assertIn("pypdf", census["refused_dependency"])
        self.assertIn("PDF 1.4", census["subset"])
        self.assertFalse(census["extracts_text_runs"])
        self.assertFalse(census["ocr_fallback"])


class TestViolationsThroughThePinnedContract(unittest.TestCase):
    def test_dirty_form_violations_all_named(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_dirty"],
                                  RULESET)
        self.assertEqual(report["verdict"], "fail")
        for violation in report["violations"]:
            self.assertIsInstance(violation["row"], int)
            self.assertTrue(violation["column"])
            self.assertTrue(violation["rule"])
            self.assertTrue(violation["reason"])

    def test_duplicate_names_first_seen_row(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_dirty"],
                                  RULESET)
        duplicates = [v for v in report["violations"]
                      if v["rule"] == "unique"]
        self.assertEqual(len(duplicates), 1)
        self.assertIn("first seen at row 2", duplicates[0]["reason"])

    def test_regex_violation_names_pattern_rule(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_dirty"],
                                  RULESET)
        regex = [v for v in report["violations"]
                 if v["rule"] == "regex"]
        self.assertEqual(len(regex), 1)
        self.assertEqual(regex[0]["column"], "field_name")

    def test_header_contract_exact(self):
        report = pdfport.validate(demo_pdfport.FIXTURES["form_ok"],
                                  RULESET)
        self.assertTrue(report["header"]["required_ok"])
        self.assertEqual(report["header"]["missing"], [])
        self.assertEqual(report["header"]["extra"], [])


if __name__ == "__main__":
    unittest.main()
