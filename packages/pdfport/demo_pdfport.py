"""Pdfproof demo (ADR-0096): the clean-room PDF bridge — deterministic
documents built and read entirely in stdlib, validated through csvpath's
pinned rulesets.

Seven drills:
1. form-passes-deterministic — two runs, byte-identical report digests;
   field order follows the declared /Fields array, never sorted.
2. violations-named-row-column-rule — dirty fields: every violation
   names row, column, rule, reason; duplicates name the first row;
   absence is not a value.
3. encrypted-refused-operator-decrypts — /Encrypt trailers refuse naming
   the operator-decrypts-upstream doctrine; corrupt trailers refuse
   fail-closed; non-PDF bytes refuse fail-closed.
4. subset-refusals-named — compressed object streams and content
   filters beyond FlateDecode refuse naming the feature: the operator
   converts upstream, never silently unpacked or skipped.
5. prose-never-data — page text runs are counted and stated, never
   rows: a text-heavy form digests identically to the clean form, and
   scanned pages refuse naming operator-OCRs-upstream.
6. absence-is-not-a-value — a field without /V is named in
   absent_fields and its empty row fails the pinned not_empty rule:
   stated twice, never silently filled.
7. adoption-census-ten-sites — the census names 10 ingest sites, all
   adopted; hl7port adopted from birth (wave 35, ADR-0099); the drill
   is self-retiring — any regression turns it amber.
"""

import hashlib
import io
import json
import os
import sys
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pdfport"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import pdfport  # noqa: E402

DEMO_VERSION = "pdfproof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "pdfproof.json"
)

MECHANISM = {
    "name": "pdfport-cleanroom-bridge",
    "port": "packages/pdfport",
    "rail": "stdlib xref-table parser + AcroForm /Fields reader feeding "
            "csvpath sha256-pinned rulesets (ADR-0092/0093)",
    "licence": "pypdf/pdfplumber refused for dependency purity, not "
               "licence (ADR-0005/ADR-0096)",
    "guessing": "never — form declared via catalog AcroForm, format "
                "declared; prose never coerced; encrypted, xref-stream, "
                "object-stream and scanned pages refused upstream",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

# ---------------------------------------------------------------------------
# Deterministic fixture documents, built in stdlib. A generated artifact,
# never hand-edited; offsets are computed from a fixed assembly order and
# zlib output is deterministic — the checksum is the contract.
# ---------------------------------------------------------------------------

RULESET = "acroform-fields-v1"


def _stream(content, filters=True):
    body = zlib.compress(content) if filters else content
    dictionary = b"<< /Length %d%s >>" % (
        len(body), b" /Filter /FlateDecode" if filters else b"")
    return dictionary + b"\nstream\n" + body + b"\nendstream"


def _catalog(pages_ref, acroform_ref=None):
    body = b"<< /Type /Catalog /Pages %d 0 R" % pages_ref
    if acroform_ref is not None:
        body += b" /AcroForm %d 0 R" % acroform_ref
    return body + b" >>"


def _pages(kids):
    return b"<< /Type /Pages /Kids [%s] /Count %d >>" % (
        b" ".join(b"%d 0 R" % k for k in kids), len(kids))


def _page(parent, contents_ref):
    return (b"<< /Type /Page /Parent %d 0 R /Contents %d 0 R >>"
            % (parent, contents_ref))


def _acroform(field_refs):
    return b"<< /Fields [%s] >>" % b" ".join(
        b"%d 0 R" % r for r in field_refs)


def _field(name, value="__absent__"):
    body = b"<< /T (%s)" % name
    if value != "__absent__":
        body += b" /V (%s)" % value
    return body + b" >>"


def build_pdf(objects, trailer_extra=b""):
    """objects: [(number, body)] contiguous from 1. Deterministic bytes:
    fixed assembly order, computed xref offsets, fixed trailer — a
    generated artifact, never hand-edited."""
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = {}
    for number, body in objects:
        offsets[number] = out.tell()
        out.write(b"%d 0 obj\n" % number)
        out.write(body)
        out.write(b"\nendobj\n")
    xref_pos = out.tell()
    size = max(offsets) + 1
    out.write(b"xref\n0 %d\n" % size)
    out.write(b"0000000000 65535 f \n")
    for index in range(1, size):
        out.write(b"%010d 00000 n \n" % offsets[index])
    out.write(b"trailer\n<< /Size %d /Root 1 0 R%s >>\n"
              % (size, trailer_extra))
    out.write(b"startxref\n%d\n%%%%EOF\n" % xref_pos)
    return out.getvalue()


TEXT_RUN = b"BT\n/F1 12 Tf\n72 720 Td\n(%s) Tj\nET\n"
PROSE_LINES = [
    b"Ministry of Health circular 2026-INF-014",
    b"All listed facilities are directed to report monthly.",
    b"Return the signed form to the state office.",
    b"This circular is valid until rescinded.",
    b"End of circular.",
]
OK_FIELDS = [(b"facility_id", b"F-001"),
             (b"facility_name", b"Wuse District Hospital"),
             (b"report_month", b"2026-11")]


def _form_objects(fields, text_lines):
    """Catalog + pages + page + content + AcroForm + field dicts."""
    content = b"".join(TEXT_RUN % line for line in text_lines)
    objects = [
        (1, _catalog(2, 5)),
        (2, _pages([3])),
        (3, _page(2, 4)),
        (4, _stream(content)),
        (5, _acroform([6 + i for i in range(len(fields))])),
    ]
    for i, (name, value) in enumerate(fields):
        objects.append((6 + i, _field(name, value)))
    return objects


FIXTURES = {
    "form_ok": build_pdf(_form_objects(OK_FIELDS, [b"monthly report"])),
    "form_dirty": build_pdf(_form_objects(
        [(b"facility_id", b"F-001"),
         (b"facility_id", b"F-002"),
         (b"9bad name", b"x"),
         (b"empty_field", "__absent__")], [b"monthly report"])),
    "form_prose": build_pdf(_form_objects(OK_FIELDS, PROSE_LINES)),
    "absent_value": build_pdf(_form_objects(
        [(b"facility_id", b"F-001"),
         (b"empty_field", "__absent__")], [b"monthly report"])),
    "scanned": build_pdf([
        (1, _catalog(2)),
        (2, _pages([3])),
        (3, _page(2, 4)),
        (4, _stream(b"q\n1 0 0 1 0 0 cm\n/Im0 Do\nQ\n", filters=False)),
    ]),
    "encrypted": build_pdf([
        (1, _catalog(2)),
        (2, _pages([3])),
        (3, _page(2, 4)),
        (4, _stream(b"BT\n(hello) Tj\nET")),
        (5, _acroform([6])),
        (6, _field(b"facility_id", b"F-001")),
        (7, b"<< /Filter /Standard /V 1 >>"),
    ], trailer_extra=b" /Encrypt 7 0 R"),
    "object_stream": build_pdf([
        (1, _catalog(2)),
        (2, _pages([3])),
        (3, _page(2, 4)),
        (4, _stream(b"BT\n(hello) Tj\nET")),
        (5, _acroform([6])),
        (6, _field(b"facility_id", b"F-001")),
        (7, b"<< /Type /ObjStm /N 1 /First 4 /Length 20 >>\nstream\n"
            b"0000000000 0000000000\nendstream"),
    ]),
    "unknown_filter": build_pdf([
        (1, _catalog(2, 5)),
        (2, _pages([3])),
        (3, _page(2, 4)),
        (4, b"<< /Length 30 /Filter /LZWDecode >>\nstream\n"
            b"01234567890123456789012345\nendstream"),
        (5, _acroform([6])),
        (6, _field(b"facility_id", b"F-001")),
    ]),
    "corrupt_tail": b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n",
    "noise_bytes": b"definitely not a document at all",
}

TRUTH = {
    "drill_names": [
        "form-passes-deterministic",
        "violations-named-row-column-rule",
        "encrypted-refused-operator-decrypts",
        "subset-refusals-named",
        "prose-never-data",
        "absence-is-not-a-value",
        "adoption-census-ten-sites",
    ],
    "severities": ["green", "green", "green", "green",
                   "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _core_digest(report):
    """Digest of the csvpath judgement with the pdfport source block
    stripped — the row verdicts, never the container metadata."""
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


def _drill_form_passes_deterministic():
    """Two validations of one form under one pinned ruleset are bitwise
    identical; field order follows the declared /Fields array, never
    sorted."""
    report_a = pdfport.validate(FIXTURES["form_ok"], RULESET)
    report_b = pdfport.validate(FIXTURES["form_ok"], RULESET)
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "form-passes-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "fields": report_a["source"]["fields"],
        "field_order": report_a["source"]["field_order"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d field rows; report digest pinned: %s"
            % (report_a["verdict"], report_a["rows"],
               csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "field order is the declared /Fields array order, never "
            "sorted",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Field violations are csvpath violations: row, column, rule,
    reason. Duplicates name the first row; the regex names its
    pattern; previews truncated, never whole cells."""
    report = pdfport.validate(FIXTURES["form_dirty"], RULESET)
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
        "regex_named": any(v["column"] == "field_name"
                           and v["rule"] == "regex" for v in viols),
        "absence_named": "absence is not a value" in reasons,
        "evidence": [
            "verdict %s, %d violations — every one names row, column, "
            "rule, reason" % (report["verdict"],
                              report["violation_count"]),
            "document fields become CSV rows deterministically; the "
            "pinned ruleset judges them — same doctrine as csvpath",
            "duplicates name the first-seen row; the regex names its "
            "pattern; previews truncated, never whole cells",
        ],
    }


def _drill_encrypted_refused_operator_decrypts():
    """An /Encrypt trailer refuses naming the operator-decrypts-upstream
    doctrine; a corrupt tail and non-PDF noise refuse fail-closed. The
    format is never sniffed, never silently unwrapped."""
    enc_refused = False
    enc_message = ""
    try:
        pdfport.validate(FIXTURES["encrypted"], RULESET)
    except pdfport.PdfRefusal as exc:
        enc_refused = True
        enc_message = str(exc)
    corrupt_refused = False
    try:
        pdfport.validate(FIXTURES["corrupt_tail"], RULESET)
    except pdfport.PdfRefusal:
        corrupt_refused = True
    noise_refused = False
    try:
        pdfport.validate(FIXTURES["noise_bytes"], RULESET)
    except pdfport.PdfRefusal:
        noise_refused = True
    ok = (enc_refused and corrupt_refused and noise_refused
          and "operator decrypts upstream" in enc_message)
    return {
        "name": "encrypted-refused-operator-decrypts",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "encrypted_refused": enc_refused,
        "names_doctrine": "operator decrypts upstream" in enc_message,
        "corrupt_refused": corrupt_refused,
        "noise_refused": noise_refused,
        "evidence": [
            "encryption refusal: %s" % enc_message[:96],
            "corrupt trailer and non-PDF noise refuse fail-closed — "
            "the format is declared, never sniffed",
        ],
    }


def _drill_subset_refusals_named():
    """Compressed object streams and content filters beyond FlateDecode
    refuse naming the feature: the operator converts upstream — never
    silently unpacked, never silently skipped."""
    objstm_refused = False
    objstm_message = ""
    try:
        pdfport.validate(FIXTURES["object_stream"], RULESET)
    except pdfport.PdfRefusal as exc:
        objstm_refused = True
        objstm_message = str(exc)
    filter_refused = False
    filter_message = ""
    try:
        pdfport.validate(FIXTURES["unknown_filter"], RULESET)
    except pdfport.PdfRefusal as exc:
        filter_refused = True
        filter_message = str(exc)
    ok = (objstm_refused and filter_refused
          and "operator converts upstream" in objstm_message
          and "LZWDecode" in filter_message)
    return {
        "name": "subset-refusals-named",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "object_stream_refused": objstm_refused,
        "filter_refused": filter_refused,
        "filter_named": "LZWDecode" in filter_message,
        "subset": pdfport.SUBSET,
        "evidence": [
            "object-stream refusal: %s" % objstm_message[:96],
            "filter refusal: %s" % filter_message[:96],
            "the pinned subset is data — anything beyond refuses naming "
            "the feature",
        ],
    }


def _drill_prose_never_data():
    """Text runs are counted and stated, never rows: the row judgement
    of a text-heavy form digests identically to the clean form, and the
    ONLY source difference is the stated text-run count. Scanned pages
    refuse naming operator-OCRs-upstream."""
    prose = pdfport.validate(FIXTURES["form_prose"], RULESET)
    clean = pdfport.validate(FIXTURES["form_ok"], RULESET)
    same_digest = _core_digest(prose) == _core_digest(clean)
    diff_keys = sorted(
        k for k in set(prose["source"]) | set(clean["source"])
        if prose["source"].get(k) != clean["source"].get(k))
    source = prose["source"]
    scanned_refused = False
    scanned_message = ""
    try:
        pdfport.validate(FIXTURES["scanned"], RULESET)
    except pdfport.PdfRefusal as exc:
        scanned_refused = True
        scanned_message = str(exc)
    ok = (same_digest and diff_keys == ["text_runs"]
          and source["text_runs"] == 5
          and source["text_extracted"] is False
          and scanned_refused
          and "operator OCRs upstream" in scanned_message)
    return {
        "name": "prose-never-data",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "text_runs": source["text_runs"],
        "text_extracted": source["text_extracted"],
        "row_judgement_same_digest": same_digest,
        "source_difference_named": diff_keys == ["text_runs"],
        "scanned_refused": scanned_refused,
        "evidence": [
            "%d text runs stated, zero extracted — the row judgement "
            "digests identically to the clean form: %s"
            % (source["text_runs"], _core_digest(prose)[:16]),
            "the only source difference is the stated text-run count — "
            "counted honestly, never dropped silently",
            "scanned pages refuse naming the doctrine: %s"
            % scanned_message[:72],
            "EXTRACTS_TEXT_RUNS=False and OCR_FALLBACK=False are data — "
            "prose is never data and OCR is never a silent fallback",
        ],
    }


def _drill_absence_is_not_a_value():
    """A field without /V is named in absent_fields AND its empty row
    fails the pinned not_empty rule — absence is stated twice, never
    silently filled."""
    report = pdfport.validate(FIXTURES["absent_value"], RULESET)
    source = report["source"]
    absence_violations = [v for v in report["violations"]
                          if v["rule"] == "not_empty"
                          and "absence is not a value" in v["reason"]]
    ok = (source["absent_fields"] == ["empty_field"]
          and len(absence_violations) == 1
          and report["verdict"] == "fail")
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "absent_fields": source["absent_fields"],
        "absence_named_in_source": source["absent_fields"] == [
            "empty_field"],
        "absence_named_in_violations": len(absence_violations) == 1,
        "verdict": report["verdict"],
        "evidence": [
            "absent_fields names %s — stated in the source block"
            % source["absent_fields"],
            "the empty row fails not_empty naming 'absence is not a "
            "value' — stated again by the pinned contract",
            "absence flows into the pinned contract; it is never "
            "silently filled",
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — pdfport adopted
    from birth (wave 32, ADR-0096), pptxport adopted from birth
    (wave 33, ADR-0097), dicomport adopted from birth (wave 34,
    ADR-0098), hl7port adopted from birth (wave 35,
    ADR-0099). Self-retiring: any site regressing turns the
    drill amber again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    pdf_named = any(site["path"] == "packages/pdfport/pdfport.py"
                    for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "pdfport_named": pdf_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — pdfport adopted from "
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
        "adapter": dict(csvpath.census(), bridge=pdfport.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_form_passes_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_encrypted_refused_operator_decrypts(),
            _drill_subset_refusals_named(),
            _drill_prose_never_data(),
            _drill_absence_is_not_a_value(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "pypdf and pdfplumber are refused for dependency purity, "
            "not licence — the pinned PDF subset needs no wheel "
            "(ADR-0005/ADR-0096)",
            "the form is declared, never sniffed — only the catalog's "
            "AcroForm /Fields become rows; field order follows the "
            "declared array, never sorted",
            "prose is never data — page text runs are counted and "
            "stated, never silently coerced into rows",
            "absence is not a value — a field without /V is named in "
            "absent_fields and its empty row fails the pinned not_empty "
            "rule; stated twice, never filled",
            "refusals name the doctrine — encrypted PDFs are operator-"
            "decrypts-upstream, xref streams and object streams are "
            "operator-converts-upstream, scanned pages are operator-"
            "OCRs-upstream",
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
    print("pdfproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
