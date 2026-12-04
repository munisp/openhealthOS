"""Tests for the pptxport clean-room presentation bridge (ADR-0097)."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))

import pptxport  # noqa: E402
import csvpath  # noqa: E402
import demo_pptxport  # noqa: E402  # fixture builder is the shared rail

RULESET = demo_pptxport.RULESET
FIXTURES = demo_pptxport.FIXTURES
OK_ROWS = demo_pptxport.OK_ROWS


def _deck(rows, prose=None, merges=None):
    slide = demo_pptxport._slide([
        demo_pptxport._shape(prose or ["Monthly indicator report"]),
        demo_pptxport._graphic_frame(
            demo_pptxport._table(rows, merges=merges)),
    ])
    return demo_pptxport.build_pptx([slide])


class TestAdapterDeclaration(unittest.TestCase):
    def test_single_adapter_no_wheel(self):
        self.assertEqual(pptxport.ADAPTER, "stdlib-cleanroom")

    def test_refused_dependency_stated(self):
        self.assertIn("python-pptx", pptxport.REFUSED_DEPENDENCY)
        self.assertIn("refused", pptxport.REFUSED_DEPENDENCY)
        self.assertIn("purity", pptxport.REFUSED_DEPENDENCY)
        self.assertIn("ADR-0005", pptxport.REFUSED_DEPENDENCY)
        self.assertIn("not for licence", pptxport.REFUSED_DEPENDENCY)

    def test_legacy_formats_stated(self):
        self.assertIn("OLE2", pptxport.LEGACY_FORMATS)
        self.assertIn("operator converts or strips macros upstream",
                      pptxport.LEGACY_FORMATS.replace(
                          "converts or strips", "converts or strips"))

    def test_subset_pinned_as_data(self):
        self.assertIn("ZIP container", pptxport.SUBSET)
        self.assertIn("a:tbl", pptxport.SUBSET)
        self.assertIn("declared authoring order", pptxport.SUBSET)

    def test_posture_flags_pinned(self):
        self.assertFalse(pptxport.EXTRACTS_TEXT_RUNS)
        self.assertFalse(pptxport.FLATTENS_MERGES)


class TestOpenFailClosed(unittest.TestCase):
    def test_str_refused(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table("indicator_name,indicator_value\n")
        self.assertIn("reads deck BYTES", str(ctx.exception))

    def test_noise_refused(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_noise"])
        self.assertIn("no ZIP signature", str(ctx.exception))
        self.assertIn("never sniffed", str(ctx.exception))

    def test_ole2_refused_names_doctrine(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_ole2"])
        self.assertIn("OLE2", str(ctx.exception))
        self.assertIn("operator converts upstream", str(ctx.exception))

    def test_macro_refused_names_doctrine(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_macro"])
        self.assertIn("vbaProject.bin", str(ctx.exception))
        self.assertIn("operator strips macros upstream",
                      str(ctx.exception))

    def test_no_presentation_part_refused(self):
        deck = demo_pptxport.build_pptx([demo_pptxport._slide([])])
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            with zipfile.ZipFile(io.BytesIO(deck)) as src:
                for name in src.namelist():
                    if name != "ppt/presentation.xml":
                        zf.writestr(name, src.read(name))
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(buf.getvalue())
        self.assertIn("no ppt/presentation.xml", str(ctx.exception))

    def test_no_slides_refused(self):
        import io
        import zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("ppt/presentation.xml", "<p:presentation/>")
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(buf.getvalue())
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_malformed_slide_xml_refused(self):
        deck = demo_pptxport.build_pptx(["not xml at all <<<"])
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("malformed XML in slide 1", str(ctx.exception))


class TestDeclarationPosture(unittest.TestCase):
    def test_single_slide_passes_selection_stated(self):
        deck = pptxport.read_table(FIXTURES["deck_ok"])
        self.assertEqual(deck["slide"], 1)
        self.assertEqual(deck["slide_selection"],
                         "single slide stated implicitly, never guessed")
        self.assertEqual(deck["headers"], ["indicator_name",
                                           "indicator_value"])
        self.assertEqual(len(deck["rows"]), 3)

    def test_row_order_declared_never_sorted(self):
        deck = pptxport.read_table(FIXTURES["deck_ok"])
        self.assertEqual([r[0] for r in deck["rows"]],
                         ["facility_coverage", "stockouts_reported",
                          "cold_chain_uptime"])

    def test_multi_slide_refuses_naming_inventory(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_multislide"])
        self.assertIn("2 slides", str(ctx.exception))
        self.assertIn("[1, 2]", str(ctx.exception))
        self.assertIn("never guessed", str(ctx.exception))

    def test_declared_slide_passes(self):
        deck = pptxport.read_table(FIXTURES["deck_multislide"], slide=2)
        self.assertEqual(deck["slide"], 2)
        self.assertEqual(deck["slide_selection"], "declared by operator")
        self.assertEqual(len(deck["rows"]), 3)

    def test_declared_slide_absent_refused(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_multislide"], slide=7)
        self.assertIn("declared slide 7 absent", str(ctx.exception))
        self.assertIn("absence is not a value", str(ctx.exception))
        self.assertIn("slides [1, 2]", str(ctx.exception))

    def test_multi_table_refuses_naming_inventory(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_multitable"])
        self.assertIn("2 tables", str(ctx.exception))
        self.assertIn("never guessed", str(ctx.exception))

    def test_declared_table_passes(self):
        deck = pptxport.read_table(FIXTURES["deck_multitable"], table=2)
        self.assertEqual(deck["table"], 2)
        self.assertEqual(len(deck["rows"]), 3)

    def test_declared_table_absent_refused(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_multitable"], table=3)
        self.assertIn("declared table 3 absent", str(ctx.exception))
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_zero_tables_refuses_prose_never_data(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(FIXTURES["deck_zero_tables"])
        self.assertIn("zero tables on declared slide 1",
                      str(ctx.exception))
        self.assertIn("3 prose paragraphs stated", str(ctx.exception))
        self.assertIn("prose is never data", str(ctx.exception))

    def test_empty_table_refused(self):
        deck = demo_pptxport.build_pptx([demo_pptxport._slide([
            demo_pptxport._graphic_frame(demo_pptxport._table([]))])])
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("zero rows", str(ctx.exception))
        self.assertIn("absence is not a value", str(ctx.exception))

    def test_empty_header_cell_refused(self):
        deck = _deck([["", "indicator_value"], ["a", "1"]])
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("header cell at column 1", str(ctx.exception))
        self.assertIn("operator declares headers upstream",
                      str(ctx.exception))


class TestProsePosture(unittest.TestCase):
    def test_prose_counted_never_rows(self):
        report = pptxport.validate(FIXTURES["deck_prose"], RULESET)
        self.assertEqual(report["source"]["prose_paragraphs"], 6)
        self.assertEqual(report["rows"], 3)
        self.assertFalse(report["source"]["text_extracted"])

    def test_prose_deck_core_digest_matches_clean_deck(self):
        prose = pptxport.validate(FIXTURES["deck_prose"], RULESET)
        clean = pptxport.validate(FIXTURES["deck_ok"], RULESET)
        self.assertEqual(demo_pptxport._core_digest(prose),
                         demo_pptxport._core_digest(clean))
        diff = sorted(
            k for k in set(prose["source"]) | set(clean["source"])
            if prose["source"].get(k) != clean["source"].get(k))
        self.assertEqual(diff, ["prose_paragraphs"])


class TestMergePosture(unittest.TestCase):
    def test_gridspan_refused_naming_kind_cell(self):
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.validate(FIXTURES["deck_merge"], RULESET)
        message = str(ctx.exception)
        self.assertIn("gridSpan", message)
        self.assertIn("slide 1 row 2 cell 2", message)
        self.assertIn("operator unmerges upstream", message)
        self.assertIn("FLATTENS_MERGES=False", message)

    def test_rowspan_refused(self):
        deck = _deck(OK_ROWS, merges={(2, 2): ' rowSpan="2"'})
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("rowSpan", str(ctx.exception))

    def test_hmerge_refused(self):
        deck = _deck(OK_ROWS, merges={(2, 2): ' hMerge="true"'})
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("hMerge", str(ctx.exception))

    def test_vmerge_refused(self):
        deck = _deck(OK_ROWS, merges={(2, 2): ' vMerge="1"'})
        with self.assertRaises(pptxport.PptxRefusal) as ctx:
            pptxport.read_table(deck)
        self.assertIn("vMerge", str(ctx.exception))


class TestAbsencePosture(unittest.TestCase):
    def test_empty_cell_named_twice(self):
        report = pptxport.validate(FIXTURES["deck_absent"], RULESET)
        self.assertEqual(report["source"]["absent_cells"],
                         ["row 3 column indicator_value"])
        self.assertEqual(report["verdict"], "fail")
        viols = [v for v in report["violations"]
                 if v["rule"] == "not_empty"]
        self.assertEqual(len(viols), 1)
        self.assertEqual(viols[0]["column"], "indicator_value")
        self.assertEqual(viols[0]["row"], 3)
        self.assertIn("absence is not a value", viols[0]["reason"])


class TestDeterminismAndSeam(unittest.TestCase):
    def test_fixture_bytes_deterministic(self):
        a = demo_pptxport.build_pptx([
            demo_pptxport._indicator_slide(
                OK_ROWS, ["Monthly indicator report"])])
        self.assertEqual(a, FIXTURES["deck_ok"])

    def test_two_validations_same_digest(self):
        a = pptxport.validate(FIXTURES["deck_ok"], RULESET)
        b = pptxport.validate(FIXTURES["deck_ok"], RULESET)
        self.assertEqual(csvpath.validate_digest(a),
                         csvpath.validate_digest(b))

    def test_source_block_shape(self):
        report = pptxport.validate(FIXTURES["deck_ok"], RULESET)
        source = report["source"]
        self.assertEqual(source["format"], "pptx")
        self.assertEqual(source["adapter"], "stdlib-cleanroom")
        self.assertEqual(source["slide_declared"], 1)
        self.assertEqual(source["slides"], 1)
        self.assertEqual(source["tables_on_slide"], 1)
        self.assertEqual(source["table_declared"], 1)
        self.assertEqual(source["rows"], 3)
        self.assertEqual(source["prose_paragraphs"], 1)
        self.assertFalse(source["text_extracted"])
        self.assertFalse(source["merges_flattened"])
        self.assertEqual(source["absent_cells"], [])

    def test_census_shape(self):
        c = pptxport.census()
        self.assertEqual(c["adapter"], "stdlib-cleanroom")
        self.assertEqual(c["version"], "1.0.0")
        self.assertIn("python-pptx", c["refused_dependency"])
        self.assertIn("OLE2", c["legacy_refused"])
        self.assertFalse(c["extracts_text_runs"])
        self.assertFalse(c["flattens_merges"])
        self.assertIn("a:tbl", c["subset"])


class TestViolationsThroughThePinnedContract(unittest.TestCase):
    def test_all_violations_named(self):
        report = pptxport.validate(FIXTURES["deck_dirty"], RULESET)
        self.assertEqual(report["verdict"], "fail")
        self.assertEqual(report["violation_count"], 3)
        for viol in report["violations"]:
            self.assertIsInstance(viol["row"], int)
            self.assertTrue(viol["column"])
            self.assertTrue(viol["rule"])
            self.assertTrue(viol["reason"])

    def test_duplicate_names_first_row(self):
        report = pptxport.validate(FIXTURES["deck_dirty"], RULESET)
        viol = next(v for v in report["violations"]
                    if v["rule"] == "unique")
        self.assertEqual(viol["row"], 4)
        self.assertIn("first seen at row 2", viol["reason"])

    def test_regex_violation_named(self):
        report = pptxport.validate(FIXTURES["deck_dirty"], RULESET)
        viol = next(v for v in report["violations"]
                    if v["rule"] == "regex")
        self.assertEqual(viol["column"], "indicator_name")
        self.assertEqual(viol["row"], 5)

    def test_header_contract_exact(self):
        report = pptxport.validate(FIXTURES["deck_ok"], RULESET)
        self.assertTrue(report["header"]["required_ok"])
        self.assertEqual(report["header"]["missing"], [])
        self.assertEqual(report["header"]["extra"], [])


if __name__ == "__main__":
    unittest.main()
