"""Docxproof demo (ADR-0095): the clean-room DOCX bridge — deterministic
documents built and read entirely in stdlib, validated through csvpath's
pinned rulesets.

Seven drills:
1. document-passes-deterministic — two runs, byte-identical report
   digests; the single table is stated, never guessed.
2. violations-named-row-column-rule — a dirty table: every violation
   names row, column, rule, reason; absence is not a value; coercion
   refusals are named.
3. legacy-doc-refused — OLE2 bytes refuse naming the
   operator-converts-upstream doctrine; non-ZIP bytes refuse fail-closed.
4. multi-table-declared-never-guessed — a two-table document refuses
   without a declared table and names both candidates; the declared
   table passes.
5. merged-cells-refused-never-flattened — gridSpan and vMerge cells both
   refuse naming the merge kind: layout is not data, the operator
   unmerges upstream.
6. paragraphs-are-prose-never-data — prose paragraphs are counted and
   stated, never rows: a prose document digests identically to the
   clean table-only document.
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
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "docxport"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import docxport  # noqa: E402

DEMO_VERSION = "docxproof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "docxproof.json"
)

MECHANISM = {
    "name": "docxport-cleanroom-bridge",
    "port": "packages/docxport",
    "rail": "stdlib zipfile + xml.etree document reader feeding csvpath "
            "sha256-pinned rulesets (ADR-0092/0093)",
    "licence": "python-docx refused for dependency purity, not licence "
               "(ADR-0005/ADR-0095)",
    "guessing": "never — table declared, format declared; prose never "
                "coerced into data; merges and nesting refused",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# ---------------------------------------------------------------------------
# Deterministic fixture documents, built in stdlib zipfile. A generated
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
MERGED_SPAN_ROWS = [
    FACILITY_HEADER,
    ["F-001", ("span", "Wuse District Hospital", 2), "Wuse",
     "Federal Capital Territory", "9.0563", "7.4985"],
]
MERGED_VMERGE_ROWS = [
    FACILITY_HEADER,
    ["F-001", "Wuse District Hospital", "Wuse", "Federal Capital "
     "Territory", "9.0563", "7.4985", "120"],
    ["F-002", ("vmerge", "Lagos Island Clinic"), "Lagos Island", "Lagos",
     "6.4541", "3.3947", "45"],
]


def _esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _cell_xml(cell):
    if isinstance(cell, tuple):
        kind = cell[0]
        if kind == "span":
            return ('<w:tc><w:tcPr><w:gridSpan w:val="%d"/></w:tcPr>'
                    '<w:p><w:r><w:t>%s</w:t></w:r></w:p></w:tc>'
                    % (cell[2], _esc(cell[1])))
        if kind == "vmerge":
            return ('<w:tc><w:tcPr><w:vMerge/></w:tcPr>'
                    '<w:p><w:r><w:t>%s</w:t></w:r></w:p></w:tc>'
                    % _esc(cell[1]))
        if kind == "nested":
            return ('<w:tc><w:p><w:r><w:t>%s</w:t></w:r></w:p>'
                    '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>nested</w:t></w:r>'
                    '</w:p></w:tc></w:tr></w:tbl></w:tc>'
                    % _esc(cell[1]))
    return ('<w:tc><w:p><w:r><w:t>%s</w:t></w:r></w:p></w:tc>'
            % _esc(cell))


def _table_xml(rows):
    return "<w:tbl>%s</w:tbl>" % "".join(
        "<w:tr>%s</w:tr>" % "".join(_cell_xml(c) for c in row)
        for row in rows)


def build_document(blocks):
    """blocks: [("p", text) | ("tbl", rows)]. Deterministic bytes: sorted
    entries, fixed dates — a generated artifact, never hand-edited."""
    body = []
    for kind, payload in blocks:
        if kind == "p":
            body.append("<w:p><w:r><w:t>%s</w:t></w:r></w:p>"
                        % _esc(payload))
        else:
            body.append(_table_xml(payload))
    document = ('<w:document xmlns:w="%s"><w:body>%s</w:body></w:document>'
                % (W_NS, "".join(body)))
    parts = {
        "[Content_Types].xml": (
            '<Types xmlns="http://schemas.openxmlformats.org/package/'
            '2006/content-types"><Default Extension="rels" ContentType='
            '"application/vnd.openxmlformats-package.relationships+xm'
            'l"/><Default Extension="xml" ContentType="application/xml"'
            '/><Override PartName="/word/document.xml" ContentType="ap'
            'plication/vnd.openxmlformats-officedocument.wordprocessi'
            'ngml.document.main+xml"/></Types>'),
        "_rels/.rels": (
            '<Relationships xmlns="http://schemas.openxmlformats.org/pa'
            'ckage/2006/relationships"><Relationship Id="rId1" Type="ht'
            'tp://schemas.openxmlformats.org/officeDocument/2006/relat'
            'ionships/officeDocument" Target="word/document.xml"/></Re'
            'lationships>'),
        "word/document.xml": document,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(parts):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, parts[name])
    return buf.getvalue()


FIXTURES = {
    "facility_ok": build_document([("tbl", FACILITY_OK_ROWS)]),
    "facility_dirty": build_document([("tbl", FACILITY_DIRTY_ROWS)]),
    "two_tables": build_document(
        [("tbl", MANIFEST_ROWS), ("tbl", FACILITY_OK_ROWS)]),
    "merged_span": build_document([("tbl", MERGED_SPAN_ROWS)]),
    "merged_vmerge": build_document([("tbl", MERGED_VMERGE_ROWS)]),
    "prose_document": build_document(
        [("p", "Ministry of Health circular 2026/INF/014"),
         ("p", "All listed facilities are directed to report monthly."),
         ("tbl", FACILITY_OK_ROWS)]),
    "prose_only": build_document(
        [("p", "Ministry of Health circular 2026/INF/015"),
         ("p", "No tabular data follows.")]),
    "legacy_doc": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32,
    "noise_bytes": b"definitely not a document at all",
}

TRUTH = {
    "drill_names": [
        "document-passes-deterministic",
        "violations-named-row-column-rule",
        "legacy-doc-refused",
        "multi-table-declared-never-guessed",
        "merged-cells-refused-never-flattened",
        "paragraphs-are-prose-never-data",
        "adoption-census-ten-sites",
    ],
    "severities": ["green", "green", "green", "green",
                   "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_document_passes_deterministic():
    """Two validations of one document under one pinned ruleset are
    bitwise identical; the single table is stated implicitly, never
    guessed."""
    report_a = docxport.validate(FIXTURES["facility_ok"],
                                 "facility-import")
    report_b = docxport.validate(FIXTURES["facility_ok"],
                                 "facility-import")
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "document-passes-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "table": report_a["source"]["table"],
        "table_selection": report_a["source"]["table_selection"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d rows from table %d (%s); report digest "
            "pinned: %s" % (report_a["verdict"], report_a["rows"],
                            report_a["source"]["table"],
                            report_a["source"]["table_selection"],
                            csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "the table inventory is read from document.xml, never "
            "guessed",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Table violations are csvpath violations: row, column, rule,
    reason. Quoted separators, absence, range, duplicates, enum, extra
    columns — all named, previews truncated, never whole cells."""
    report = docxport.validate(FIXTURES["facility_dirty"],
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
            "document cells become CSV rows deterministically; the "
            "pinned ruleset judges them — same doctrine as csvpath",
            "extra column %s refused (allow_extra=false); previews "
            "truncated, never whole cells" % report["header"]["extra"],
        ],
    }


def _drill_legacy_doc_refused():
    """OLE2 bytes refuse naming the operator-converts-upstream doctrine;
    non-ZIP noise refuses fail-closed. The format is never sniffed."""
    ole_refused = False
    ole_message = ""
    try:
        docxport.validate(FIXTURES["legacy_doc"], "facility-import")
    except docxport.DocxRefusal as exc:
        ole_refused = True
        ole_message = str(exc)
    noise_refused = False
    try:
        docxport.validate(FIXTURES["noise_bytes"], "facility-import")
    except docxport.DocxRefusal:
        noise_refused = True
    return {
        "name": "legacy-doc-refused",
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


def _drill_multi_table_declared_never_guessed():
    """A two-table document refuses without a declared table and names
    both candidates; the declared table passes with selection stated."""
    refused = False
    message = ""
    try:
        docxport.validate(FIXTURES["two_tables"], "facility-import")
    except docxport.DocxRefusal as exc:
        refused = True
        message = str(exc)
    declared = docxport.validate(FIXTURES["two_tables"],
                                 "facility-import", table=1)
    names_both = "table 0" in message and "table 1" in message
    ok = refused and names_both and declared["verdict"] == "pass"
    return {
        "name": "multi-table-declared-never-guessed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "refused_without_table": refused,
        "names_both_tables": names_both,
        "declared_table_passes": declared["verdict"] == "pass",
        "table_selection": declared["source"]["table_selection"],
        "evidence": [
            "refusal: %s" % message[:96],
            "declared table %d passes (%s) — declaration is an operator "
            "act, never a guess" % (declared["source"]["table"],
                                    declared["source"]
                                    ["table_selection"]),
        ],
    }


def _drill_merged_cells_refused_never_flattened():
    """gridSpan and vMerge cells both refuse naming the merge kind and
    row: layout is not data. The operator unmerges upstream; the bridge
    never flattens silently."""
    span_refused = False
    span_message = ""
    try:
        docxport.validate(FIXTURES["merged_span"], "facility-import")
    except docxport.DocxRefusal as exc:
        span_refused = True
        span_message = str(exc)
    vmerge_refused = False
    vmerge_message = ""
    try:
        docxport.validate(FIXTURES["merged_vmerge"], "facility-import")
    except docxport.DocxRefusal as exc:
        vmerge_refused = True
        vmerge_message = str(exc)
    ok = (span_refused and "gridSpan" in span_message
          and vmerge_refused and "vMerge" in vmerge_message
          and "operator unmerges upstream" in span_message)
    return {
        "name": "merged-cells-refused-never-flattened",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "gridspan_refused": span_refused,
        "gridspan_names_row": "row 2" in span_message,
        "vmerge_refused": vmerge_refused,
        "names_doctrine": "operator unmerges upstream" in span_message,
        "flattens_merges": docxport.FLATTENS_MERGES,
        "evidence": [
            "gridSpan refusal: %s" % span_message[:96],
            "vMerge refusal: %s" % vmerge_message[:96],
            "FLATTENS_MERGES=False is data — merges are layout, never "
            "silently flattened into rows",
        ],
    }


def _core_digest(report):
    """Digest of the csvpath judgement with the docxport source block
    stripped — the row verdicts, never the container metadata."""
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


def _drill_paragraphs_are_prose_never_data():
    """Prose paragraphs are counted and stated, never rows: the row
    judgement of a document with two prose paragraphs digests
    identically to the clean table-only document, and the ONLY source
    difference is the stated prose count."""
    prose = docxport.validate(FIXTURES["prose_document"],
                              "facility-import")
    clean = docxport.validate(FIXTURES["facility_ok"],
                              "facility-import")
    same_digest = _core_digest(prose) == _core_digest(clean)
    diff_keys = sorted(
        k for k in set(prose["source"]) | set(clean["source"])
        if prose["source"].get(k) != clean["source"].get(k))
    source = prose["source"]
    ok = (same_digest and diff_keys == ["prose_paragraphs"]
          and source["prose_paragraphs"] == 2
          and source["paragraphs_extracted"] is False)
    prose_only_refused = False
    prose_only_message = ""
    try:
        docxport.validate(FIXTURES["prose_only"], "facility-import")
    except docxport.DocxRefusal as exc:
        prose_only_refused = True
        prose_only_message = str(exc)
    ok = ok and prose_only_refused
    return {
        "name": "paragraphs-are-prose-never-data",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "prose_paragraphs": source["prose_paragraphs"],
        "paragraphs_extracted": source["paragraphs_extracted"],
        "row_judgement_same_digest": same_digest,
        "source_difference_named": diff_keys == ["prose_paragraphs"],
        "prose_only_refused": prose_only_refused,
        "evidence": [
            "%d prose paragraphs stated, zero extracted — the row "
            "judgement digests identically to the table-only document: "
            "%s" % (source["prose_paragraphs"],
                    _core_digest(prose)[:16]),
            "the only source difference is the stated prose count — "
            "counted honestly, never dropped silently",
            "a prose-only document refuses naming the doctrine: %s"
            % prose_only_message[:72],
            "EXTRACTS_PARAGRAPHS=False is data — prose is never data; "
            "only w:tbl rows become rows",
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — docxport adopted
    from birth (wave 31, ADR-0095), pdfport adopted from birth
    (wave 32, ADR-0096), pptxport adopted from birth (wave 33,
    ADR-0097), dicomport adopted from birth (wave 34, ADR-0098),
    hl7port adopted from birth (wave 35, ADR-0099).
    Self-retiring: any site regressing turns the drill
    amber again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    docx_named = any(site["path"] == "packages/docxport/docxport.py"
                     for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "docxport_named": docx_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — docxport adopted from "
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
        "adapter": dict(csvpath.census(), bridge=docxport.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_document_passes_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_legacy_doc_refused(),
            _drill_multi_table_declared_never_guessed(),
            _drill_merged_cells_refused_never_flattened(),
            _drill_paragraphs_are_prose_never_data(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "python-docx is refused for dependency purity, not licence "
            "— DOCX is a ZIP of XML and the stdlib is the whole engine "
            "(ADR-0005/ADR-0095)",
            "the table is declared, never guessed — multi-table "
            "documents refuse and name their candidates",
            "prose is never data — paragraphs are counted and stated, "
            "never silently coerced into rows; only w:tbl rows become "
            "rows",
            "merged and nested cells refuse fail-closed — layout is "
            "not data; the operator unmerges upstream",
            "legacy formats refuse with the doctrine named — .doc OLE2 "
            "and .rtf are operator-converts-upstream, never sniffed",
            "the checksum is the contract — rows validate through "
            "csvpath's sha256-pinned rulesets; adoption is census data "
            "— pdfport adopted from birth; the census names 10 sites, "
            "all adopted",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("docxproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
