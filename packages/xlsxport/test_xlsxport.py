"""Tests for the xlsxport clean-room workbook bridge (ADR-0094)."""

from __future__ import annotations

import os
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))

import xlsxport  # noqa: E402
import csvpath  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
import demo_xlsxport  # noqa: E402

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32
NOISE = b"definitely not a workbook at all"


def _wb(rows, sheet="Facilities"):
    return demo_xlsxport.build_workbook([(sheet, rows)])


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(xlsxport.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("openpyxl", xlsxport.REFUSED_DEPENDENCY)
        self.assertIn("dependency purity", xlsxport.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", xlsxport.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", xlsxport.REFUSED_DEPENDENCY)

    def test_legacy_formats_stated(self):
        self.assertIn("OLE2", xlsxport.LEGACY_FORMATS)
        self.assertIn(".xlsb", xlsxport.LEGACY_FORMATS)
        self.assertIn("operator", xlsxport.LEGACY_FORMATS)

    def test_formulas_never_evaluated_pinned_as_data(self):
        self.assertFalse(xlsxport.EVALUATES_FORMULAS)

    def test_stdlib_only(self):
        self.assertIsNone(sys.modules.get("openpyxl"))


class TestOpenFailClosed(unittest.TestCase):
    def test_str_input_refused(self):
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate("not-bytes", "facility-import")
        self.assertIn("BYTES", str(ctx.exception))
        self.assertIn("csvpath", str(ctx.exception))

    def test_ole2_refused_naming_doctrine(self):
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate(OLE2, "facility-import")
        self.assertIn("OLE2", str(ctx.exception))
        self.assertIn("operator converts upstream",
                      str(ctx.exception))

    def test_non_zip_refused(self):
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate(NOISE, "facility-import")
        self.assertIn("no ZIP signature", str(ctx.exception))

    def test_corrupt_zip_refused_never_crash(self):
        corrupt = b"PK\x03\x04" + b"\x00" * 16
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate(corrupt, "facility-import")
        self.assertIn("corrupt ZIP container", str(ctx.exception))


class TestSheetDeclaration(unittest.TestCase):
    def test_multi_sheet_refuses_without_declaration(self):
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate(demo_xlsxport.FIXTURES["two_sheets"],
                              "facility-import")
        self.assertIn("Manifest", str(ctx.exception))
        self.assertIn("Facilities", str(ctx.exception))
        self.assertIn("never guessed", str(ctx.exception))

    def test_declared_sheet_passes(self):
        report = xlsxport.validate(demo_xlsxport.FIXTURES["two_sheets"],
                                   "facility-import", sheet="Facilities")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(report["source"]["sheet"], "Facilities")
        self.assertEqual(report["source"]["sheet_selection"], "declared")

    def test_declared_sheet_absent_refused_naming_inventory(self):
        with self.assertRaises(xlsxport.XlsxRefusal) as ctx:
            xlsxport.validate(demo_xlsxport.FIXTURES["two_sheets"],
                              "facility-import", sheet="Ghosts")
        self.assertIn("'Ghosts'", str(ctx.exception))
        self.assertIn("Manifest", str(ctx.exception))
        self.assertIn("Facilities", str(ctx.exception))

    def test_single_sheet_implicit_stated(self):
        report = xlsxport.validate(demo_xlsxport.FIXTURES["facility_ok"],
                                   "facility-import")
        self.assertEqual(report["verdict"], "pass")
        self.assertEqual(
            report["source"]["sheet_selection"],
            "implicit (single-sheet workbook, stated)")

    def test_sheet_inventory_read_never_guessed(self):
        workbook = xlsxport.read_workbook(
            demo_xlsxport.FIXTURES["two_sheets"])
        self.assertEqual(workbook["sheets"], ["Manifest", "Facilities"])


class TestFormulaPosture(unittest.TestCase):
    def test_cached_value_used(self):
        report = xlsxport.validate(
            demo_xlsxport.FIXTURES["formula_workbook"], "facility-import")
        beds_row2 = [v for v in report["violations"]
                     if v["column"] == "beds" and v["row"] == 2]
        self.assertEqual(beds_row2, [])

    def test_uncached_formula_is_absence_named(self):
        report = xlsxport.validate(
            demo_xlsxport.FIXTURES["formula_workbook"], "facility-import")
        absence = [v for v in report["violations"]
                   if v["column"] == "beds" and v["rule"] == "not_empty"]
        self.assertEqual(len(absence), 1)
        self.assertIn("absence is not a value", absence[0]["reason"])

    def test_formula_count_and_evaluated_false_in_source(self):
        report = xlsxport.validate(
            demo_xlsxport.FIXTURES["formula_workbook"], "facility-import")
        self.assertEqual(report["source"]["formula_cells"], 2)
        self.assertFalse(report["source"]["formulas_evaluated"])
        self.assertIn("not a spreadsheet engine",
                      report["source"]["formulas_stated"])


class TestSharedStringsEquivalence(unittest.TestCase):
    def test_inline_and_shared_same_digest(self):
        inline = xlsxport.validate(demo_xlsxport.FIXTURES["facility_ok"],
                                   "facility-import")
        shared = xlsxport.validate(
            demo_xlsxport.FIXTURES["facility_ok_shared"], "facility-import")
        self.assertEqual(csvpath.validate_digest(inline),
                         csvpath.validate_digest(shared))
        self.assertEqual(inline["verdict"], "pass")

    def test_shared_strings_file_resolved(self):
        workbook = xlsxport.read_workbook(
            demo_xlsxport.FIXTURES["facility_ok_shared"])
        rows = workbook["rows"]["Facilities"]
        self.assertEqual(rows[0], demo_xlsxport.FACILITY_HEADER)
        self.assertEqual(rows[1][1], "Wuse District Hospital")


class TestDeterminismAndSeam(unittest.TestCase):
    def test_fixture_bytes_deterministic(self):
        a = demo_xlsxport.build_workbook(
            [("Facilities", demo_xlsxport.FACILITY_OK_ROWS)])
        b = demo_xlsxport.build_workbook(
            [("Facilities", demo_xlsxport.FACILITY_OK_ROWS)])
        self.assertEqual(a, b)

    def test_fixture_zip_entries_sorted_fixed_dates(self):
        with zipfile.ZipFile(
                __import__("io").BytesIO(
                    demo_xlsxport.FIXTURES["facility_ok"])) as zf:
            names = [i.filename for i in zf.infolist()]
            self.assertEqual(names, sorted(names))
            for info in zf.infolist():
                self.assertEqual(info.date_time, (1980, 1, 1, 0, 0, 0))

    def test_two_validations_same_digest(self):
        a = xlsxport.validate(demo_xlsxport.FIXTURES["facility_ok"],
                              "facility-import")
        b = xlsxport.validate(demo_xlsxport.FIXTURES["facility_ok"],
                              "facility-import")
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_report_extends_csvpath_report_with_source(self):
        report = xlsxport.validate(demo_xlsxport.FIXTURES["facility_ok"],
                                   "facility-import")
        self.assertEqual(report["source"]["format"], "xlsx")
        self.assertEqual(report["source"]["adapter"], "stdlib-cleanroom")
        self.assertIn("ruleset", report)
        self.assertIn("violations", report)
        self.assertIn("violation_count", report)

    def test_census_shape(self):
        census = xlsxport.census()
        self.assertEqual(census["adapter"], "stdlib-cleanroom")
        self.assertEqual(census["version"], xlsxport.__version__)
        self.assertFalse(census["evaluates_formulas"])
        self.assertIn("openpyxl", census["refused_dependency"])


class TestViolationsThroughThePinnedContract(unittest.TestCase):
    def test_dirty_workbook_violations_named(self):
        report = xlsxport.validate(
            demo_xlsxport.FIXTURES["facility_dirty"], "facility-import")
        self.assertEqual(report["verdict"], "fail")
        for viol in report["violations"]:
            self.assertIsInstance(viol["row"], int)
            self.assertTrue(viol["column"])
            self.assertTrue(viol["rule"])
            self.assertTrue(viol["reason"])

    def test_quoted_separator_refusal_surfaces_from_workbook(self):
        report = xlsxport.validate(
            demo_xlsxport.FIXTURES["facility_dirty"], "facility-import")
        reasons = " ".join(v["reason"] for v in report["violations"])
        self.assertIn("thousands-separator coercion refused", reasons)

    def test_excel_serial_date_passes_through_named_never_converted(self):
        rows = [demo_xlsxport.FACILITY_HEADER,
                ["F-001", "Wuse District Hospital", "Wuse",
                 "Federal Capital Territory", "9.0563", "7.4985", "120"]]
        # Serial dates belong to a date-ruled ruleset; use claims-batch
        # where a serial number fails the ISO rule NAMED.
        claims_rows = [
            ["claim_id", "member_id", "scheme", "service_date",
             "tariff_kobo", "facility_id"],
            ["C-001", "M-001", "NHIA", "46214", "150000", "F-001"],
        ]
        report = xlsxport.validate(_wb(claims_rows), "claims-batch")
        date_viol = [v for v in report["violations"]
                     if v["column"] == "service_date"]
        self.assertEqual(len(date_viol), 1)
        self.assertEqual(date_viol[0]["rule"], "date")
        self.assertIn("not ISO YYYY-MM-DD", date_viol[0]["reason"])
        self.assertEqual(rows[0][0], "facility_id")  # fixture untouched


if __name__ == "__main__":
    unittest.main()
