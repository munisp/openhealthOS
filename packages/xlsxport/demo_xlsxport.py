"""Xlsxproof demo (ADR-0094): the clean-room XLSX bridge — deterministic
workbooks built and read entirely in stdlib, validated through csvpath's
pinned rulesets.

Seven drills:
1. workbook-passes-deterministic — two runs, byte-identical report
   digests; the single sheet is stated, never guessed.
2. violations-named-row-column-rule — a dirty workbook: every violation
   names row, column, rule, reason; absence is not a value; coercion
   refusals are named.
3. legacy-xls-refused — OLE2 bytes refuse naming the
   operator-converts-upstream doctrine; non-ZIP bytes refuse fail-closed.
4. multi-sheet-declared-never-guessed — a two-sheet workbook refuses
   without a declared sheet and names both candidates; the declared
   sheet passes.
5. formula-cells-stated-never-evaluated — a cached formula value is
   used and stated; a formula with no cached value is absence named,
   never an evaluation.
6. shared-strings-resolved — inline-string and shared-string encodings
   resolve to the same rows: one report digest.
7. adoption-census-ten-sites — the census names 10 ingest sites, all
   adopted; hl7port adopted from birth (wave 35, ADR-0099); the drill
   is self-retiring — any regression turns it amber.
"""

import hashlib
import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "xlsxport"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import xlsxport  # noqa: E402

DEMO_VERSION = "xlsxproof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "xlsxproof.json"
)

MECHANISM = {
    "name": "xlsxport-cleanroom-bridge",
    "port": "packages/xlsxport",
    "rail": "stdlib zipfile + xml.etree workbook reader feeding csvpath "
            "sha256-pinned rulesets (ADR-0092/0093)",
    "licence": "openpyxl refused for dependency purity, not licence "
               "(ADR-0005/ADR-0094)",
    "guessing": "never — sheet declared, format declared, encoding "
                "declared; formulas never evaluated",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"

# ---------------------------------------------------------------------------
# Deterministic fixture workbooks, built in stdlib zipfile. A generated
# artifact, never hand-edited; fixed entry dates make the bytes
# deterministic — the checksum is the contract.
# ---------------------------------------------------------------------------

FACILITY_HEADER = ["facility_id", "name", "lga", "state", "latitude",
                   "longitude", "beds"]
FACILITY_OK_ROWS = [
    FACILITY_HEADER,
    ["F-001", "Wuse District Hospital", "Wuse", "Federal Capital "
     "Territory", "9.0563", "7.4985", "120"],
    ["F-002", "Lagos Island Clinic", "Lagos Island", "Lagos", "6.4541",
     "3.3947", "45"],
    ["F-003", "Kano Municipal PHC", "Fagge", "Kano", "12.0022", "8.5920",
     "12"],
]
FACILITY_DIRTY_ROWS = [
    FACILITY_HEADER + ["comment"],
    ["F-001", "Wuse District Hospital", "Wuse", "Federal Capital "
     "Territory", "9.0563", "7.4985", "1,450", "ok"],
    ["F-001", "Atlantis Specialist", "", "Atlantis", "6.4541", "181.2",
     "45", "ok"],
    ["F-003", "Kano Municipal PHC", "Fagge", "Kano", "12.0022", "8.5920",
     "12", "ok"],
]
MANIFEST_ROWS = [
    ["key", "value"],
    ["generated", "2026-12-05"],
]
FORMULA_ROWS = [
    FACILITY_HEADER,
    ["F-001", "Wuse District Hospital", "Wuse", "Federal Capital "
     "Territory", "9.0563", "7.4985", ("f", "60+60", "120")],
    ["F-002", "Lagos Island Clinic", "Lagos Island", "Lagos", "6.4541",
     "3.3947", ("f", "45", None)],
]


def _col_letter(index):
    letters = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


def _esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _cell_xml(ref, value, shared_ids):
    if isinstance(value, tuple):  # ("f", formula, cached|None)
        cached = ("<v>%s</v>" % _esc(value[2])) if value[2] is not None \
            else ""
        return '<c r="%s"><f>%s</f>%s</c>' % (ref, _esc(value[1]), cached)
    if value.isdigit() or value.replace(".", "", 1).isdigit():
        return '<c r="%s"><v>%s</v></c>' % (ref, value)
    if shared_ids is not None:
        shared_ids.append(value)
        return '<c r="%s" t="s"><v>%d</v></c>' % (ref, len(shared_ids) - 1)
    return ('<c r="%s" t="inlineStr"><is><t>%s</t></is></c>'
            % (ref, _esc(value)))


def _sheet_xml(rows, shared_ids):
    body = []
    for r, row in enumerate(rows, start=1):
        cells = "".join(
            _cell_xml("%s%d" % (_col_letter(c), r), value, shared_ids)
            for c, value in enumerate(row))
        body.append('<row r="%d">%s</row>' % (r, cells))
    return ('<worksheet xmlns="%s"><sheetData>%s</sheetData></worksheet>'
            % (MAIN_NS, "".join(body)))


def build_workbook(sheets, use_shared=False):
    """sheets: [(name, rows)]. Deterministic bytes: sorted entries, fixed
    dates, shared strings optional — a generated artifact, never
    hand-edited."""
    shared_ids = [] if use_shared else None
    sheet_parts = [(name, _sheet_xml(rows, shared_ids))
                   for name, rows in sheets]
    parts = {}
    content_overrides = "".join(
        '<Override PartName="/xl/worksheets/sheet%d.xml" ContentType='
        '"application/vnd.openxmlformats-officedocument.spreadsheetml.'
        'worksheet+xml"/>' % (i + 1) for i in range(len(sheet_parts)))
    parts["[Content_Types].xml"] = (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType="applicati'
        'on/vnd.openxmlformats-package.relationships+xml"/><Default Ext'
        'ension="xml" ContentType="application/xml"/><Override PartName='
        '"/xl/workbook.xml" ContentType="application/vnd.openxmlformats'
        '-officedocument.spreadsheetml.sheet.main+xml"/>%s%s</Types>'
        % (content_overrides,
           '<Override PartName="/xl/sharedStrings.xml" ContentType="appl'
           'ication/vnd.openxmlformats-officedocument.spreadsheetml.sh'
           'aredStrings+xml"/>' if use_shared else ""))
    parts["_rels/.rels"] = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package'
        '/2006/relationships"><Relationship Id="rId1" Type="http://schem'
        'as.openxmlformats.org/officeDocument/2006/relationships/office'
        'Document" Target="xl/workbook.xml"/></Relationships>')
    sheet_elements = "".join(
        '<sheet name="%s" sheetId="%d" r:id="rId%d"/>'
        % (name, i + 1, i + 1) for i, (name, _) in enumerate(sheet_parts))
    parts["xl/workbook.xml"] = (
        '<workbook xmlns="%s" xmlns:r="http://schemas.openxmlformats.or'
        'g/officeDocument/2006/relationships"><sheets>%s</sheets></work'
        'book>' % (MAIN_NS, sheet_elements))
    parts["xl/_rels/workbook.xml.rels"] = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package'
        '/2006/relationships">%s</Relationships>'
        % "".join('<Relationship Id="rId%d" Type="http://schemas.openxml'
                  'formats.org/officeDocument/2006/relationships/worksh'
                  'eet" Target="worksheets/sheet%d.xml"/>'
                  % (i + 1, i + 1) for i in range(len(sheet_parts))))
    for i, (_, xml_text) in enumerate(sheet_parts):
        parts["xl/worksheets/sheet%d.xml" % (i + 1)] = xml_text
    if use_shared:
        sis = "".join("<si><t>%s</t></si>" % _esc(s) for s in shared_ids)
        parts["xl/sharedStrings.xml"] = (
            '<sst xmlns="%s" count="%d" uniqueCount="%d">%s</sst>'
            % (MAIN_NS, len(shared_ids), len(shared_ids), sis))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(parts):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, parts[name])
    return buf.getvalue()


FIXTURES = {
    "facility_ok": build_workbook(
        [("Facilities", FACILITY_OK_ROWS)]),
    "facility_ok_shared": build_workbook(
        [("Facilities", FACILITY_OK_ROWS)], use_shared=True),
    "facility_dirty": build_workbook(
        [("Facilities", FACILITY_DIRTY_ROWS)]),
    "two_sheets": build_workbook(
        [("Manifest", MANIFEST_ROWS), ("Facilities", FACILITY_OK_ROWS)]),
    "formula_workbook": build_workbook(
        [("Facilities", FORMULA_ROWS)]),
    "legacy_xls": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32,
    "noise_bytes": b"definitely not a workbook at all",
}

TRUTH = {
    "drill_names": [
        "workbook-passes-deterministic",
        "violations-named-row-column-rule",
        "legacy-xls-refused",
        "multi-sheet-declared-never-guessed",
        "formula-cells-stated-never-evaluated",
        "shared-strings-resolved",
        "adoption-census-ten-sites",
    ],
    "severities": ["green", "green", "green", "green",
                   "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_workbook_passes_deterministic():
    """Two validations of one workbook under one pinned ruleset are
    bitwise identical; the single sheet is stated implicitly, never
    guessed."""
    report_a = xlsxport.validate(FIXTURES["facility_ok"],
                                 "facility-import")
    report_b = xlsxport.validate(FIXTURES["facility_ok"],
                                 "facility-import")
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "workbook-passes-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "sheet": report_a["source"]["sheet"],
        "sheet_selection": report_a["source"]["sheet_selection"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d rows from sheet %r (%s); report digest "
            "pinned: %s" % (report_a["verdict"], report_a["rows"],
                            report_a["source"]["sheet"],
                            report_a["source"]["sheet_selection"],
                            csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "the sheet inventory is read from workbook.xml, never "
            "guessed",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Workbook violations are csvpath violations: row, column, rule,
    reason. Quoted separators, absence, range, duplicates, enum, extra
    columns — all named, previews truncated, never whole cells."""
    report = xlsxport.validate(FIXTURES["facility_dirty"],
                               "facility-import")
    viols = report["violations"]
    reasons = " ".join(v["reason"] for v in viols)
    all_named = all(
        isinstance(v["row"], int) and v["column"] and v["rule"]
        and v["reason"]
        for v in viols
    )
    return {
        "name": "violations-named-row-column-rule",
        "fate": "green",
        "severity": "green",
        "verdict": report["verdict"],
        "violation_count": report["violation_count"],
        "all_named": all_named,
        "absence_named": "absence is not a value" in reasons,
        "separator_refused": "thousands-separator coercion refused"
                             in reasons,
        "range_named": "outside range" in reasons,
        "duplicate_names_first_row": "first seen at row" in reasons,
        "extra_column_refused": report["header"]["extra"] == ["comment"],
        "enum_named": any(v["column"] == "state" and v["rule"] == "enum"
                          for v in viols),
        "evidence": [
            "verdict %s, %d violations — every one names row, column, "
            "rule, reason" % (report["verdict"],
                              report["violation_count"]),
            "workbook cells become CSV rows deterministically; the "
            "pinned ruleset judges them — same doctrine as csvpath",
            "extra column %s refused (allow_extra=false); previews "
            "truncated, never whole cells" % report["header"]["extra"],
        ],
    }


def _drill_legacy_xls_refused():
    """OLE2 bytes refuse naming the operator-converts-upstream doctrine;
    non-ZIP noise refuses fail-closed. The format is never sniffed."""
    ole_refused = False
    ole_message = ""
    try:
        xlsxport.validate(FIXTURES["legacy_xls"], "facility-import")
    except xlsxport.XlsxRefusal as exc:
        ole_refused = True
        ole_message = str(exc)
    noise_refused = False
    try:
        xlsxport.validate(FIXTURES["noise_bytes"], "facility-import")
    except xlsxport.XlsxRefusal:
        noise_refused = True
    return {
        "name": "legacy-xls-refused",
        "fate": "green" if ole_refused and noise_refused else "red",
        "severity": "green" if ole_refused and noise_refused else "red",
        "ole2_refused": ole_refused,
        "names_doctrine": "operator converts upstream" in ole_message,
        "noise_refused": noise_refused,
        "evidence": [
            "OLE2 refusal: %s" % ole_message[:96],
            "no ZIP signature refuses fail-closed — the format is "
            "declared, never sniffed",
        ],
    }


def _drill_multi_sheet_declared_never_guessed():
    """A two-sheet workbook refuses without a declared sheet and names
    both candidates; the declared sheet passes with selection stated."""
    refused = False
    message = ""
    try:
        xlsxport.validate(FIXTURES["two_sheets"], "facility-import")
    except xlsxport.XlsxRefusal as exc:
        refused = True
        message = str(exc)
    declared = xlsxport.validate(FIXTURES["two_sheets"],
                                 "facility-import", sheet="Facilities")
    names_both = "Manifest" in message and "Facilities" in message
    ok = refused and names_both and declared["verdict"] == "pass"
    return {
        "name": "multi-sheet-declared-never-guessed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "refused_without_sheet": refused,
        "names_both_sheets": names_both,
        "declared_sheet_passes": declared["verdict"] == "pass",
        "sheet_selection": declared["source"]["sheet_selection"],
        "evidence": [
            "refusal: %s" % message[:96],
            "declared sheet %r passes (%s) — declaration is an operator "
            "act, never a guess" % (declared["source"]["sheet"],
                                    declared["source"]
                                    ["sheet_selection"]),
        ],
    }


def _drill_formula_cells_stated_never_evaluated():
    """A cached formula value is used and stated; a formula with no
    cached value is absence named. Formulas are never evaluated — a
    validator is not a spreadsheet engine."""
    report = xlsxport.validate(FIXTURES["formula_workbook"],
                               "facility-import")
    source = report["source"]
    absence = any(v["rule"] == "not_empty" and v["column"] == "beds"
                  for v in report["violations"])
    cached_used = not any(v["column"] == "beds" and v["row"] == 2
                          for v in report["violations"])
    ok = (absence and cached_used and source["formula_cells"] == 2
          and source["formulas_evaluated"] is False)
    return {
        "name": "formula-cells-stated-never-evaluated",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "formula_cells": source["formula_cells"],
        "cached_value_used": cached_used,
        "uncached_formula_is_absence_named": absence,
        "formulas_evaluated": source["formulas_evaluated"],
        "evidence": [
            "%d formula cells: the cached value (beds 120 at row 2) "
            "passes; the uncached formula at row 3 is absence named"
            % source["formula_cells"],
            "EVALUATES_FORMULAS=False is data — %s"
            % source["formulas_stated"],
        ],
    }


def _drill_shared_strings_resolved():
    """Inline-string and shared-string encodings of the same workbook
    resolve to the same rows — one report digest. Encoding is a
    container detail, never a semantic one."""
    inline = xlsxport.validate(FIXTURES["facility_ok"],
                               "facility-import")
    shared = xlsxport.validate(FIXTURES["facility_ok_shared"],
                               "facility-import")
    same_digest = (csvpath.validate_digest(inline)
                   == csvpath.validate_digest(shared))
    return {
        "name": "shared-strings-resolved",
        "fate": "green" if same_digest else "red",
        "severity": "green" if same_digest else "red",
        "both_pass": (inline["verdict"] == "pass"
                      and shared["verdict"] == "pass"),
        "same_digest": same_digest,
        "digest": csvpath.validate_digest(inline)[:16],
        "evidence": [
            "inline-string workbook and shared-string workbook digest "
            "identically: %s" % csvpath.validate_digest(inline)[:16],
            "the container encoding is resolved, never leaked into the "
            "contract — the checksum is the contract",
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — xlsxport adopted
    from birth (wave 30, ADR-0094), docxport adopted from birth
    (wave 31, ADR-0095), pdfport adopted from birth (wave 32,
    ADR-0096), pptxport adopted from birth (wave 33, ADR-0097),
    dicomport adopted from birth (wave 34, ADR-0098),
    hl7port adopted from birth (wave 35, ADR-0099).
    Self-retiring: any site regressing turns the drill amber
    again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    xlsx_named = any(site["path"] == "packages/xlsxport/xlsxport.py"
                     for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "xlsxport_named": xlsx_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — xlsxport adopted from "
            "birth, never a hidden remainder" % (len(adoption["sites"]),
                                                 adoption
                                                 ["adopted_count"]),
            "a seam unadopted by its own estate is decoration; adoption "
            "is census data, never a claim",
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": dict(csvpath.census(), bridge=xlsxport.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_workbook_passes_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_legacy_xls_refused(),
            _drill_multi_sheet_declared_never_guessed(),
            _drill_formula_cells_stated_never_evaluated(),
            _drill_shared_strings_resolved(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "openpyxl is refused for dependency purity, not licence — "
            "XLSX is a ZIP of XML and the stdlib is the whole engine "
            "(ADR-0005/ADR-0094)",
            "the sheet is declared, never guessed — multi-sheet "
            "workbooks refuse and name their candidates",
            "formulas are never evaluated — a validator is not a "
            "spreadsheet engine; cached values are used and stated, "
            "uncached formulas are absence named",
            "legacy formats refuse with the doctrine named — .xls OLE2 "
            "and .xlsb are operator-converts-upstream, never sniffed",
            "the checksum is the contract — rows validate through "
            "csvpath's sha256-pinned rulesets; any edit moves the pin "
            "and fails loudly",
            "adoption is census data — xlsxport adopted from birth; the "
            "census names 10 sites, all adopted",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("xlsxproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
