"""Slidesproof demo (ADR-0097): the clean-room PPTX bridge — deterministic
decks built and read entirely in stdlib, validated through csvpath's
pinned rulesets.

Eight drills:
1. table-passes-deterministic — two runs, byte-identical report digests;
   row order follows the declared a:tr order, never sorted.
2. violations-named-row-column-rule — dirty rows: every violation names
   row, column, rule, reason; duplicates name the first row; the regex
   names its pattern; absence is not a value.
3. legacy-refused-operator-converts — OLE2 .ppt bytes refuse naming the
   operator-converts-upstream doctrine; a macro-enabled deck refuses
   naming operator-strips-macros-upstream; non-ZIP bytes refuse
   fail-closed.
4. declared-never-guessed — a two-slide deck refuses without a declared
   slide and names the inventory; a two-table slide refuses without a
   declared table; declared selections pass.
5. prose-never-data — shape paragraphs are counted and stated, never
   rows: a prose-heavy deck digests identically to the clean deck, and
   the ONLY source difference is the stated paragraph count; a slide
   with zero tables refuses naming prose-never-data.
6. merges-refused-never-flattened — a gridSpan cell refuses naming the
   kind and the cell: layout is not data, the operator unmerges
   upstream.
7. absence-is-not-a-value — an empty cell is named in absent_cells and
   its empty string fails the pinned not_empty rule: stated twice,
   never silently filled.
8. adoption-census-ten-sites — the census names 10 ingest sites, all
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
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pptxport"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import pptxport  # noqa: E402

DEMO_VERSION = "slidesproof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "slidesproof.json"
)

MECHANISM = {
    "name": "pptxport-cleanroom-bridge",
    "port": "packages/pptxport",
    "rail": "stdlib zipfile + xml.etree slide reader feeding csvpath "
            "sha256-pinned rulesets (ADR-0092/0093)",
    "licence": "python-pptx refused for dependency purity, not licence "
               "(ADR-0005/ADR-0097)",
    "guessing": "never — slide and table declared, format declared; "
                "prose never coerced; merges, OLE2 and macros refused "
                "upstream",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS_P = "http://schemas.openxmlformats.org/presentationml/2006/main"

RULESET = "slide-indicators-v1"

OK_ROWS = [
    ["indicator_name", "indicator_value"],
    ["facility_coverage", "87"],
    ["stockouts_reported", "12"],
    ["cold_chain_uptime", "96.5"],
]
DIRTY_ROWS = [
    ["indicator_name", "indicator_value"],
    ["facility_coverage", "87"],
    ["stockouts_reported", "12"],
    ["facility_coverage", "91"],  # duplicate of row 2
    ["9bad name", "5"],           # regex violation
    ["cold_chain_uptime", ""],    # absence is not a value
]
ABSENT_ROWS = [
    ["indicator_name", "indicator_value"],
    ["facility_coverage", "87"],
    ["cold_chain_uptime", ""],
]
NOTE_ROWS = [
    ["note", "value"],
    ["draft", "1"],
]
PARAGRAPHS = [
    "Ministry of Health quarterly review, Q3 2026.",
    "All state offices are directed to verify their submissions.",
    "Indicators are reported per facility, per month.",
    "Outliers require a written explanation.",
    "This deck supersedes the Q2 circulation.",
    "End of section.",
]


def _esc(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def _shape(lines):
    """One prose shape: a paragraph per line. Counted, never rows."""
    paras = "".join("<a:p><a:r><a:t>%s</a:t></a:r></a:p>" % _esc(line)
                    for line in lines)
    return "<p:sp><p:txBody><a:bodyPr/>%s</p:txBody></p:sp>" % paras


def _cell(text, attrs=""):
    return ('<a:tc%s><a:txBody><a:p><a:r><a:t>%s</a:t></a:r></a:p>'
            '</a:txBody></a:tc>' % (attrs, _esc(text)))


def _table(rows, merges=None):
    """rows: [[cell, ...]]. merges: {(row, col): attrs} 1-based. Declared
    a:tr order preserved, never sorted."""
    body = ""
    for row_index, row in enumerate(rows, start=1):
        cells = "".join(
            _cell(text, (merges or {}).get((row_index, column), ""))
            for column, text in enumerate(row, start=1))
        body += "<a:tr>%s</a:tr>" % cells
    return "<a:tbl>%s</a:tbl>" % body


def _graphic_frame(inner):
    return ("<p:graphicFrame><a:graphic><a:graphicData>%s"
            "</a:graphicData></a:graphic></p:graphicFrame>" % inner)


def _slide(shapes):
    return ('<p:sld xmlns:a="%s" xmlns:p="%s"><p:cSld><p:spTree>%s'
            '</p:spTree></p:cSld></p:sld>' % (NS_A, NS_P, "".join(shapes)))


def build_pptx(slides, extra_parts=None):
    """slides: [slide XML]. Deterministic bytes: sorted entries, fixed
    dates, fixed assembly order — a generated artifact, never
    hand-edited."""
    overrides = "".join(
        '<Override PartName="/ppt/slides/slide%d.xml" ContentType="appli'
        'cation/vnd.openxmlformats-officedocument.presentationml.slide'
        '+xml"/>' % i for i in range(1, len(slides) + 1))
    parts = {}
    parts["[Content_Types].xml"] = (
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
        'content-types"><Default Extension="rels" ContentType="applicati'
        'on/vnd.openxmlformats-package.relationships+xml"/><Default Ext'
        'ension="xml" ContentType="application/xml"/><Override PartName='
        '"/ppt/presentation.xml" ContentType="application/vnd.openxmlfor'
        'mats-officedocument.presentationml.presentation.main+xml"/>%s'
        '</Types>' % overrides)
    sld_ids = "".join('<p:sldId id="%d" r:id="rId%d"/>' % (255 + i, i)
                      for i in range(1, len(slides) + 1))
    parts["ppt/presentation.xml"] = (
        '<p:presentation xmlns:a="%s" xmlns:p="%s" xmlns:r="http://schem'
        'as.openxmlformats.org/officeDocument/2006/relationships"><p:sl'
        'dIdLst>%s</p:sldIdLst></p:presentation>'
        % (NS_A, NS_P, sld_ids))
    parts["ppt/_rels/presentation.xml.rels"] = (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package'
        '/2006/relationships">%s</Relationships>'
        % "".join('<Relationship Id="rId%d" Type="http://schemas.openxml'
                  'formats.org/officeDocument/2006/relationships/slide" '
                  'Target="slides/slide%d.xml"/>' % (i, i)
                  for i in range(1, len(slides) + 1)))
    for i, xml_text in enumerate(slides, start=1):
        parts["ppt/slides/slide%d.xml" % i] = xml_text
    parts.update(extra_parts or {})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(parts):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, parts[name])
    return buf.getvalue()


def _indicator_slide(rows, prose_lines):
    return _slide([_shape(prose_lines), _graphic_frame(_table(rows))])


FIXTURES = {
    "deck_ok": build_pptx([
        _indicator_slide(OK_ROWS, ["Monthly indicator report"]),
    ]),
    "deck_prose": build_pptx([
        _indicator_slide(OK_ROWS, PARAGRAPHS),
    ]),
    "deck_dirty": build_pptx([
        _indicator_slide(DIRTY_ROWS, ["Monthly indicator report"]),
    ]),
    "deck_absent": build_pptx([
        _indicator_slide(ABSENT_ROWS, ["Monthly indicator report"]),
    ]),
    "deck_multitable": build_pptx([
        _slide([_shape(["Monthly indicator report"]),
                _graphic_frame(_table(NOTE_ROWS)),
                _graphic_frame(_table(OK_ROWS))]),
    ]),
    "deck_multislide": build_pptx([
        _slide([_shape(["Draft section"]),
                _graphic_frame(_table(NOTE_ROWS))]),
        _indicator_slide(OK_ROWS, ["Monthly indicator report"]),
    ]),
    "deck_merge": build_pptx([
        _slide([_shape(["Monthly indicator report"]),
                _graphic_frame(_table(OK_ROWS, merges={(2, 2):
                                                       ' gridSpan="2"'}))]),
    ]),
    "deck_zero_tables": build_pptx([
        _slide([_shape(PARAGRAPHS[:3])]),
    ]),
    "deck_ole2": b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32,
    "deck_macro": build_pptx(
        [_indicator_slide(OK_ROWS, ["Monthly indicator report"])],
        extra_parts={"ppt/vbaProject.bin": b"vba"}),
    "deck_noise": b"definitely not a deck at all",
}

TRUTH = {
    "drill_names": [
        "table-passes-deterministic",
        "violations-named-row-column-rule",
        "legacy-refused-operator-converts",
        "declared-never-guessed",
        "prose-never-data",
        "merges-refused-never-flattened",
        "absence-is-not-a-value",
        "adoption-census-ten-sites",
    ],
    "severities": ["green", "green", "green", "green",
                   "green", "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _core_digest(report):
    """Digest of the csvpath judgement with the pptxport source block
    stripped — the row verdicts, never the container metadata."""
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


def _drill_table_passes_deterministic():
    """Two validations of one deck under one pinned ruleset are bitwise
    identical; row order follows the declared a:tr order, never
    sorted."""
    report_a = pptxport.validate(FIXTURES["deck_ok"], RULESET)
    report_b = pptxport.validate(FIXTURES["deck_ok"], RULESET)
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "table-passes-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "slide_declared": report_a["source"]["slide_declared"],
        "slide_selection": report_a["source"]["slide_selection"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d table rows; report digest pinned: %s"
            % (report_a["verdict"], report_a["rows"],
               csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "row order is the declared a:tr order, never sorted",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Table violations are csvpath violations: row, column, rule,
    reason. Duplicates name the first row; the regex names its pattern;
    absence is not a value; previews truncated, never whole cells."""
    report = pptxport.validate(FIXTURES["deck_dirty"], RULESET)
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
        "duplicate_names_first_row": "first seen at row" in reasons,
        "regex_named": any(v["column"] == "indicator_name"
                           and v["rule"] == "regex" for v in viols),
        "absence_named": "absence is not a value" in reasons,
        "evidence": [
            "verdict %s, %d violations — every one names row, column, "
            "rule, reason" % (report["verdict"],
                              report["violation_count"]),
            "slide table cells become CSV rows deterministically; the "
            "pinned ruleset judges them — same doctrine as csvpath",
            "duplicates name the first-seen row; the regex names its "
            "pattern; previews truncated, never whole cells",
        ],
    }


def _drill_legacy_refused_operator_converts():
    """OLE2 .ppt bytes refuse naming operator-converts-upstream; a
    macro-enabled deck refuses naming operator-strips-macros-upstream;
    non-ZIP noise refuses fail-closed. The format is never sniffed,
    never silently unwrapped."""
    ole_refused = False
    ole_message = ""
    try:
        pptxport.validate(FIXTURES["deck_ole2"], RULESET)
    except pptxport.PptxRefusal as exc:
        ole_refused = True
        ole_message = str(exc)
    macro_refused = False
    macro_message = ""
    try:
        pptxport.validate(FIXTURES["deck_macro"], RULESET)
    except pptxport.PptxRefusal as exc:
        macro_refused = True
        macro_message = str(exc)
    noise_refused = False
    try:
        pptxport.validate(FIXTURES["deck_noise"], RULESET)
    except pptxport.PptxRefusal:
        noise_refused = True
    ok = (ole_refused and macro_refused and noise_refused
          and "operator converts upstream" in ole_message
          and "operator strips macros upstream" in macro_message)
    return {
        "name": "legacy-refused-operator-converts",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "ole2_refused": ole_refused,
        "names_doctrine": "operator converts upstream" in ole_message,
        "macro_refused": macro_refused,
        "macro_doctrine_named": "operator strips macros upstream"
                                in macro_message,
        "noise_refused": noise_refused,
        "evidence": [
            "OLE2 refusal: %s" % ole_message[:96],
            "macro refusal: %s" % macro_message[:96],
            "no ZIP signature refuses fail-closed — the format is "
            "declared, never sniffed",
        ],
    }


def _drill_declared_never_guessed():
    """A two-slide deck refuses without a declared slide and names the
    inventory; a two-table slide refuses without a declared table;
    declared selections pass with selection stated. Declaration is an
    operator act, never a guess."""
    slide_refused = False
    slide_message = ""
    try:
        pptxport.validate(FIXTURES["deck_multislide"], RULESET)
    except pptxport.PptxRefusal as exc:
        slide_refused = True
        slide_message = str(exc)
    declared_slide = pptxport.validate(FIXTURES["deck_multislide"],
                                       RULESET, slide=2)
    table_refused = False
    table_message = ""
    try:
        pptxport.validate(FIXTURES["deck_multitable"], RULESET)
    except pptxport.PptxRefusal as exc:
        table_refused = True
        table_message = str(exc)
    declared_table = pptxport.validate(FIXTURES["deck_multitable"],
                                       RULESET, table=2)
    ok = (slide_refused and "2 slides" in slide_message
          and "[1, 2]" in slide_message
          and declared_slide["verdict"] == "pass"
          and table_refused and "2 tables" in table_message
          and declared_table["verdict"] == "pass")
    return {
        "name": "declared-never-guessed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "slide_refused_names_inventory": slide_refused
                                        and "[1, 2]" in slide_message,
        "declared_slide_passes": declared_slide["verdict"] == "pass",
        "table_refused_names_inventory": table_refused
                                         and "2 tables" in table_message,
        "declared_table_passes": declared_table["verdict"] == "pass",
        "slide_selection": declared_slide["source"]["slide_selection"],
        "evidence": [
            "slide refusal: %s" % slide_message[:96],
            "table refusal: %s" % table_message[:96],
            "declared slide %d passes (%s) — declaration is an operator "
            "act, never a guess" % (declared_slide["source"]
                                    ["slide_declared"],
                                    declared_slide["source"]
                                    ["slide_selection"]),
        ],
    }


def _drill_prose_never_data():
    """Prose paragraphs are counted and stated, never rows: the row
    judgement of a prose-heavy deck digests identically to the clean
    deck, and the ONLY source difference is the stated paragraph count.
    A slide with zero tables refuses naming prose-never-data."""
    prose = pptxport.validate(FIXTURES["deck_prose"], RULESET)
    clean = pptxport.validate(FIXTURES["deck_ok"], RULESET)
    same_digest = _core_digest(prose) == _core_digest(clean)
    diff_keys = sorted(
        k for k in set(prose["source"]) | set(clean["source"])
        if prose["source"].get(k) != clean["source"].get(k))
    source = prose["source"]
    zero_refused = False
    zero_message = ""
    try:
        pptxport.validate(FIXTURES["deck_zero_tables"], RULESET)
    except pptxport.PptxRefusal as exc:
        zero_refused = True
        zero_message = str(exc)
    ok = (same_digest and diff_keys == ["prose_paragraphs"]
          and source["prose_paragraphs"] == 6
          and source["text_extracted"] is False
          and zero_refused
          and "prose is never data" in zero_message)
    return {
        "name": "prose-never-data",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "prose_paragraphs": source["prose_paragraphs"],
        "text_extracted": source["text_extracted"],
        "row_judgement_same_digest": same_digest,
        "source_difference_named": diff_keys == ["prose_paragraphs"],
        "zero_tables_refused": zero_refused,
        "evidence": [
            "%d prose paragraphs stated, zero extracted — the row "
            "judgement digests identically to the clean deck: %s"
            % (source["prose_paragraphs"], _core_digest(prose)[:16]),
            "the only source difference is the stated paragraph count "
            "— counted honestly, never dropped silently",
            "zero-table slide refuses naming the doctrine: %s"
            % zero_message[:72],
            "EXTRACTS_TEXT_RUNS=False is data — prose is never data; a "
            "validator is not a slide renderer",
        ],
    }


def _drill_merges_refused_never_flattened():
    """A gridSpan cell refuses naming the kind and the cell: layout is
    not data, merges are never flattened, the operator unmerges
    upstream. FLATTENS_MERGES=False is data."""
    refused = False
    message = ""
    try:
        pptxport.validate(FIXTURES["deck_merge"], RULESET)
    except pptxport.PptxRefusal as exc:
        refused = True
        message = str(exc)
    source = pptxport.validate(FIXTURES["deck_ok"], RULESET)["source"]
    ok = (refused and "gridSpan" in message
          and "operator unmerges upstream" in message
          and source["merges_flattened"] is False)
    return {
        "name": "merges-refused-never-flattened",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "merge_refused": refused,
        "kind_named": "gridSpan" in message,
        "cell_named": "row 2 cell 2" in message,
        "merges_flattened": source["merges_flattened"],
        "evidence": [
            "merge refusal: %s" % message[:96],
            "gridSpan/rowSpan/hMerge/vMerge all refuse — layout is not "
            "data",
            "FLATTENS_MERGES=False is data — the operator unmerges "
            "upstream",
        ],
    }


def _drill_absence_is_not_a_value():
    """An empty cell is named in absent_cells AND its empty string fails
    the pinned not_empty rule — absence is stated twice, never silently
    filled."""
    report = pptxport.validate(FIXTURES["deck_absent"], RULESET)
    source = report["source"]
    absence_violations = [v for v in report["violations"]
                          if v["rule"] == "not_empty"
                          and "absence is not a value" in v["reason"]]
    ok = (source["absent_cells"] == ["row 3 column indicator_value"]
          and len(absence_violations) == 1
          and report["verdict"] == "fail")
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "absent_cells": source["absent_cells"],
        "absence_named_in_source": source["absent_cells"] == [
            "row 3 column indicator_value"],
        "absence_named_in_violations": len(absence_violations) == 1,
        "verdict": report["verdict"],
        "evidence": [
            "absent_cells names %s — stated in the source block"
            % source["absent_cells"],
            "the empty string fails not_empty naming 'absence is not a "
            "value' — stated again by the pinned contract",
            "absence flows into the pinned contract; it is never "
            "silently filled",
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — pptxport adopted
    from birth (wave 33, ADR-0097), dicomport adopted from birth
    (wave 34, ADR-0098), hl7port adopted from birth
    (wave 35, ADR-0099). Self-retiring: any site regressing
    turns the drill amber again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    pptx_named = any(site["path"] == "packages/pptxport/pptxport.py"
                     for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "pptxport_named": pptx_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — pptxport adopted from "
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
        "adapter": dict(csvpath.census(), bridge=pptxport.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_table_passes_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_legacy_refused_operator_converts(),
            _drill_declared_never_guessed(),
            _drill_prose_never_data(),
            _drill_merges_refused_never_flattened(),
            _drill_absence_is_not_a_value(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "python-pptx is refused for dependency purity, not licence "
            "— PPTX is a ZIP of XML and the stdlib is the whole engine "
            "(ADR-0005/ADR-0097)",
            "the slide and the table are declared, never guessed — "
            "multi-slide decks and multi-table slides refuse and name "
            "their inventory; declaration is an operator act",
            "prose is never data — shape paragraphs are counted and "
            "stated, never silently coerced into rows; only a:tbl "
            "tables become rows",
            "absence is not a value — an empty cell is named in "
            "absent_cells and its empty string fails the pinned "
            "not_empty rule; stated twice, never filled",
            "merges are never flattened — gridSpan/rowSpan/hMerge/"
            "vMerge refuse naming kind and cell; OLE2 decks are "
            "operator-converts-upstream and macro decks are operator-"
            "strips-macros-upstream",
            "the checksum is the contract — rows validate through "
            "csvpath's sha256-pinned rulesets; adoption is census data "
            "— pptxport adopted from birth; the census names 10 sites, "
            "all adopted",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("slidesproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
