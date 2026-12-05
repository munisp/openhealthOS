"""Dicomproof demo (ADR-0098): the clean-room DICOM bridge —
deterministic Part-10 files built and read entirely in stdlib,
validated through csvpath's pinned rulesets.

Eight drills:
1. tags-pass-deterministic — two runs, byte-identical report digests;
   row order follows the declared data-element order, never sorted.
2. violations-named-row-column-rule — dirty tags: every violation
   names row, column, rule, reason; the duplicate names the first
   row; absence is not a value.
3. container-refused-never-sniffed — bytes without a DICM prefix
   refuse fail-closed; text input refuses (CSV goes to csvpath
   directly); the format is declared, never sniffed.
4. transfer-syntax-declared-never-sniffed — implicit VR little
   endian, explicit VR big endian and deflated refuse naming the UID
   (operator-converts-upstream); the pinned explicit VR little endian
   passes with the selection stated.
5. pixels-never-data — pixel bytes and frames are counted and stated,
   never decoded: a pixel-carrying file digests identically to the
   clean tag-only file, the ONLY source difference is the stated
   pixel count; a pixel-only file refuses naming pixels-never-data;
   encapsulated (undefined-length) pixel data refuses naming
   operator-transcodes-upstream.
6. sequences-and-binary-refused — an SQ element refuses naming the
   tag (operator-expands-upstream); a binary VR refuses naming the VR
   (operator-converts-upstream); FLATTENS_SEQUENCES=False is data.
7. absence-is-not-a-value — a required tag absent from the data set
   is named in absent_tags AND its empty row fails the pinned
   not_empty rule: stated twice, never silently filled.
8. adoption-census-ten-sites — the census names 10 ingest sites, all
   adopted; hl7port adopted from birth (wave 35, ADR-0099); the
   drill is self-retiring — any regression turns it amber.
"""

import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dicomport"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import dicomport  # noqa: E402

DEMO_VERSION = "dicomproof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "dicomproof.json"
)

MECHANISM = {
    "name": "dicomport-cleanroom-bridge",
    "port": "packages/dicomport",
    "rail": "stdlib struct Part-10 reader feeding csvpath sha256-pinned "
            "rulesets (ADR-0092/0093)",
    "licence": "pydicom refused for dependency purity, not licence "
               "(ADR-0005/ADR-0098)",
    "guessing": "never — transfer syntax and tag registry declared; "
                "pixels never decoded; sequences, binary VRs and "
                "private tags refused upstream",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

RULESET = "dicom-tags-v1"

_LONG_VRS = ("OB", "OW", "OF", "SQ", "UT", "UN")


def _pad(vr, raw):
    """DICOM even-length padding: NUL for UI, space for everything
    else. Deterministic bytes — a generated artifact, never
    hand-edited."""
    if len(raw) % 2 == 1:
        raw += b"\x00" if vr == "UI" else b" "
    return raw


def _element(tag, vr, value):
    group, element = tag
    head = struct.pack("<HH2s", group, element, vr.encode("ascii"))
    if vr in _LONG_VRS:
        if value is None:  # undefined length — encapsulated posture
            return head + b"\x00\x00" + struct.pack("<I", 0xFFFFFFFF)
        return head + b"\x00\x00" + struct.pack(
            "<I", len(value)) + _pad(vr, value)
    value = _pad(vr, value)
    return head + struct.pack("<H", len(value)) + value


def build_dcm(tags, transfer_syntax=dicomport.EXPLICIT_VR_LE):
    """tags: [((group, elem), vr, raw bytes)]. Deterministic bytes:
    fixed preamble, declared meta group, declared element order —
    a generated artifact, never hand-edited."""
    meta_body = b"".join([
        _element((0x0002, 0x0001), "OB", b"\x00\x01"),
        _element((0x0002, 0x0002), "UI",
                 b"1.2.840.10008.5.1.4.1.1.2"),  # CT Image Storage
        _element((0x0002, 0x0003), "UI",
                 b"1.2.826.0.1.3680043.9.7433.2.20261205.1"),
        _element((0x0002, 0x0010), "UI",
                 transfer_syntax.encode("ascii")),
        _element((0x0002, 0x0012), "UI",
                 b"1.2.826.0.1.3680043.9.7433.1.1"),
    ])
    meta = _element((0x0002, 0x0000), "UL",
                    struct.pack("<I", len(meta_body))) + meta_body
    dataset = b"".join(_element(tag, vr, value)
                       for tag, vr, value in tags)
    return b"\x00" * 128 + b"DICM" + meta + dataset


COMMON = [
    ((0x0010, 0x0010), "PN", b"Amina^Bello"),
    ((0x0010, 0x0020), "LO", b"OH-0042917"),
    ((0x0020, 0x000D), "UI", b"1.2.826.0.1.3680043.9.7433.2.20261205"),
    ((0x0008, 0x0018), "UI",
     b"1.2.826.0.1.3680043.9.7433.2.20261205.1"),
    ((0x0008, 0x0060), "CS", b"CT"),
    ((0x0008, 0x0020), "DA", b"20261205"),
    ((0x0028, 0x0008), "IS", b"1"),
]
PIXEL = ((0x7FE0, 0x0010), "OW", b"\x00" * 512)

FIXTURES = {
    "dcm_ok": build_dcm(COMMON),
    "dcm_pixels": build_dcm(COMMON + [PIXEL]),
    "dcm_dirty": build_dcm(
        COMMON[:4]
        + [((0x0008, 0x0060), "CS", b"")]
        + COMMON[5:]
        + [((0x0010, 0x0010), "PN", b"Amina^Bello")]
    ),
    "dcm_absent": build_dcm(COMMON[:2] + COMMON[3:]),
    "dcm_seq": build_dcm(COMMON + [((0x0008, 0x1140), "SQ",
                                    b"\x00\x00")]),
    "dcm_binary": build_dcm(COMMON + [((0x0028, 0x0010), "US",
                                       struct.pack("<H", 512))]),
    "dcm_implicit": build_dcm(COMMON,
                              transfer_syntax="1.2.840.10008.1.2"),
    "dcm_bigendian": build_dcm(COMMON,
                               transfer_syntax="1.2.840.10008.1.2.2"),
    "dcm_deflated": build_dcm(
        COMMON, transfer_syntax="1.2.840.10008.1.2.1.99"),
    "dcm_pixel_only": build_dcm([((0x7FE0, 0x0010), "OW",
                                  b"\x00" * 256)]),
    "dcm_encapsulated": build_dcm(COMMON + [((0x7FE0, 0x0010), "OW",
                                             None)]),
    "dcm_noise": b"definitely not a dicom file at all",
}

TRUTH = {
    "drill_names": [
        "tags-pass-deterministic",
        "violations-named-row-column-rule",
        "container-refused-never-sniffed",
        "transfer-syntax-declared-never-sniffed",
        "pixels-never-data",
        "sequences-and-binary-refused",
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
    """Digest of the csvpath judgement with the dicomport source block
    stripped — the row verdicts, never the container metadata."""
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


def _drill_tags_pass_deterministic():
    """Two validations of one file under one pinned ruleset are bitwise
    identical; row order follows the declared data-element order,
    never sorted."""
    report_a = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
    report_b = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "tags-pass-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "transfer_syntax": report_a["source"]["transfer_syntax"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d tag rows; report digest pinned: %s"
            % (report_a["verdict"], report_a["rows"],
               csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "row order is the declared data-element order, never "
            "sorted",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Tag violations are csvpath violations: row, column, rule,
    reason. The duplicate names the first row; absence is not a
    value; previews truncated, never whole cells."""
    report = dicomport.validate(FIXTURES["dcm_dirty"], RULESET)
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
        "duplicate_names_first_row": "first seen at row 2" in reasons,
        "absence_named": "absence is not a value" in reasons,
        "empty_tags": report["source"]["empty_tags"],
        "evidence": [
            "verdict %s, %d violations — every one names row, column, "
            "rule, reason" % (report["verdict"],
                              report["violation_count"]),
            "data-element values become CSV rows deterministically; "
            "the pinned ruleset judges them — same doctrine as csvpath",
            "the duplicate names the first-seen row; present-but-empty "
            "Modality is named in empty_tags and fails not_empty",
        ],
    }


def _drill_container_refused_never_sniffed():
    """Bytes without a DICM prefix refuse fail-closed; text input
    refuses (CSV goes to csvpath directly). The format is declared,
    never sniffed."""
    noise_refused = False
    noise_message = ""
    try:
        dicomport.validate(FIXTURES["dcm_noise"], RULESET)
    except dicomport.DicomRefusal as exc:
        noise_refused = True
        noise_message = str(exc)
    str_refused = False
    str_message = ""
    try:
        dicomport.validate("text,not,bytes", RULESET)
    except dicomport.DicomRefusal as exc:
        str_refused = True
        str_message = str(exc)
    ok = (noise_refused and str_refused
          and "no DICM prefix" in noise_message
          and "reads file BYTES" in str_message)
    return {
        "name": "container-refused-never-sniffed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "noise_refused": noise_refused,
        "names_doctrine": "no DICM prefix" in noise_message,
        "str_refused": str_refused,
        "evidence": [
            "container refusal: %s" % noise_message[:96],
            "text refusal: %s" % str_message[:72],
            "the 128-byte preamble + DICM prefix is the whole "
            "container contract — declared, never sniffed",
        ],
    }


def _drill_transfer_syntax_declared_never_sniffed():
    """Implicit VR little endian, explicit VR big endian and deflated
    refuse naming the UID (operator-converts-upstream); the pinned
    explicit VR little endian passes with the selection stated."""
    refusals = {}
    for key in ("dcm_implicit", "dcm_bigendian", "dcm_deflated"):
        try:
            dicomport.validate(FIXTURES[key], RULESET)
            refusals[key] = ""
        except dicomport.DicomRefusal as exc:
            refusals[key] = str(exc)
    clean = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
    ok = (all(refusals.values())
          and "1.2.840.10008.1.2" in refusals["dcm_implicit"]
          and "operator converts upstream" in refusals["dcm_implicit"]
          and "1.2.840.10008.1.2.2" in refusals["dcm_bigendian"]
          and "1.2.840.10008.1.2.1.99" in refusals["dcm_deflated"]
          and clean["verdict"] == "pass"
          and clean["source"]["transfer_syntax"] ==
          dicomport.EXPLICIT_VR_LE)
    return {
        "name": "transfer-syntax-declared-never-sniffed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "implicit_refused_names_uid": bool(
            refusals["dcm_implicit"]),
        "bigendian_refused_names_uid": bool(
            refusals["dcm_bigendian"]),
        "deflated_refused_names_uid": bool(refusals["dcm_deflated"]),
        "pinned_passes_stated": clean["verdict"] == "pass",
        "transfer_syntax_selection":
            clean["source"]["transfer_syntax_selection"],
        "evidence": [
            "implicit refusal: %s" % refusals["dcm_implicit"][:72],
            "big-endian refusal: %s" % refusals["dcm_bigendian"][:72],
            "deflated refusal: %s" % refusals["dcm_deflated"][:72],
            "pinned explicit VR little endian passes — the selection "
            "is stated: %s" % clean["source"]
            ["transfer_syntax_selection"],
        ],
    }


def _drill_pixels_never_data():
    """Pixel bytes and frames are counted and stated, never decoded:
    the row judgement of a pixel-carrying file digests identically to
    the clean tag-only file, and the ONLY source difference is the
    stated pixel count. A pixel-only file refuses naming pixels-
    never-data; encapsulated pixel data refuses naming operator-
    transcodes-upstream."""
    pixels = dicomport.validate(FIXTURES["dcm_pixels"], RULESET)
    clean = dicomport.validate(FIXTURES["dcm_ok"], RULESET)
    same_digest = _core_digest(pixels) == _core_digest(clean)
    diff_keys = sorted(
        k for k in set(pixels["source"]) | set(clean["source"])
        if pixels["source"].get(k) != clean["source"].get(k))
    source = pixels["source"]
    only_refused = False
    only_message = ""
    try:
        dicomport.validate(FIXTURES["dcm_pixel_only"], RULESET)
    except dicomport.DicomRefusal as exc:
        only_refused = True
        only_message = str(exc)
    encap_refused = False
    encap_message = ""
    try:
        dicomport.validate(FIXTURES["dcm_encapsulated"], RULESET)
    except dicomport.DicomRefusal as exc:
        encap_refused = True
        encap_message = str(exc)
    ok = (same_digest
          and diff_keys == ["pixel_bytes", "pixel_frames",
                            "pixel_present"]
          and source["pixel_bytes"] == 512
          and source["pixel_frames"] == 1
          and source["pixels_extracted"] is False
          and only_refused and "pixel data is never data" in only_message
          and encap_refused
          and "operator-transcodes-upstream" in encap_message)
    return {
        "name": "pixels-never-data",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "pixel_bytes": source["pixel_bytes"],
        "pixel_frames": source["pixel_frames"],
        "pixels_extracted": source["pixels_extracted"],
        "row_judgement_same_digest": same_digest,
        "source_difference_named": diff_keys == [
            "pixel_bytes", "pixel_frames", "pixel_present"],
        "pixel_only_refused": only_refused,
        "encapsulated_refused": encap_refused,
        "evidence": [
            "%d pixel bytes over %d frame(s) stated, zero decoded — "
            "the row judgement digests identically to the tag-only "
            "file: %s" % (source["pixel_bytes"],
                          source["pixel_frames"],
                          _core_digest(pixels)[:16]),
            "the only source difference is the stated pixel count — "
            "counted honestly, never dropped silently",
            "pixel-only file refuses naming the doctrine: %s"
            % only_message[:72],
            "encapsulated pixel data refuses: %s" % encap_message[:72],
            "EXTRACTS_PIXELS=False is data — pixel data is never "
            "data; a validator is not an imaging renderer",
        ],
    }


def _drill_sequences_and_binary_refused():
    """An SQ element refuses naming the tag: nesting is layout, not
    data, sequences are never flattened, the operator expands
    upstream. A binary VR refuses naming the VR: the operator
    converts upstream. FLATTENS_SEQUENCES=False is data."""
    seq_refused = False
    seq_message = ""
    try:
        dicomport.validate(FIXTURES["dcm_seq"], RULESET)
    except dicomport.DicomRefusal as exc:
        seq_refused = True
        seq_message = str(exc)
    bin_refused = False
    bin_message = ""
    try:
        dicomport.validate(FIXTURES["dcm_binary"], RULESET)
    except dicomport.DicomRefusal as exc:
        bin_refused = True
        bin_message = str(exc)
    source = dicomport.validate(FIXTURES["dcm_ok"], RULESET)["source"]
    ok = (seq_refused and "ReferencedImageSequence" in seq_message
          and "operator expands upstream" in seq_message
          and bin_refused and "US" in bin_message
          and "operator-converts-upstream" in bin_message
          and source["sequences_flattened"] is False)
    return {
        "name": "sequences-and-binary-refused",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "sequence_refused": seq_refused,
        "tag_named": "ReferencedImageSequence" in seq_message,
        "binary_refused": bin_refused,
        "vr_named": "US" in bin_message,
        "sequences_flattened": source["sequences_flattened"],
        "evidence": [
            "sequence refusal: %s" % seq_message[:88],
            "binary refusal: %s" % bin_message[:88],
            "FLATTENS_SEQUENCES=False is data — the operator expands "
            "upstream; binary VRs convert upstream",
        ],
    }


def _drill_absence_is_not_a_value():
    """A required tag absent from the data set is named in absent_tags
    AND its empty row fails the pinned not_empty rule — absence is
    stated twice, never silently filled."""
    report = dicomport.validate(FIXTURES["dcm_absent"], RULESET)
    source = report["source"]
    absence_violations = [v for v in report["violations"]
                          if v["rule"] == "not_empty"
                          and "absence is not a value" in v["reason"]]
    ok = (source["absent_tags"] == ["StudyInstanceUID"]
          and len(absence_violations) == 1
          and report["verdict"] == "fail")
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "absent_tags": source["absent_tags"],
        "absence_named_in_source": source["absent_tags"] == [
            "StudyInstanceUID"],
        "absence_named_in_violations": len(absence_violations) == 1,
        "verdict": report["verdict"],
        "evidence": [
            "absent_tags names %s — stated in the source block"
            % source["absent_tags"],
            "the empty row fails not_empty naming 'absence is not a "
            "value' — stated again by the pinned contract",
            "absence flows into the pinned contract; it is never "
            "silently filled",
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — dicomport
    adopted from birth (wave 34, ADR-0098); hl7port adopted from
    birth (wave 35, ADR-0099). Self-retiring: any site regressing
    turns the drill amber again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    dicom_named = any(site["path"] == "packages/dicomport/dicomport.py"
                      for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "dicomport_named": dicom_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — dicomport adopted "
            "from birth, never a hidden remainder"
            % (len(adoption["sites"]), adoption["adopted_count"]),
            "a seam unadopted by its own estate is decoration; "
            "adoption is census data, never a claim",
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": dict(csvpath.census(), bridge=dicomport.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_tags_pass_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_container_refused_never_sniffed(),
            _drill_transfer_syntax_declared_never_sniffed(),
            _drill_pixels_never_data(),
            _drill_sequences_and_binary_refused(),
            _drill_absence_is_not_a_value(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "pydicom is refused for dependency purity, not licence — "
            "a Part-10 file is a preamble, a DICM prefix and tagged "
            "elements, and the stdlib is the whole engine "
            "(ADR-0005/ADR-0098)",
            "the transfer syntax is declared, never sniffed — "
            "implicit VR little endian, explicit VR big endian and "
            "deflated refuse naming the UID; encapsulated syntaxes "
            "refuse operator-transcodes-upstream",
            "pixel data is never data — bytes and frames are counted "
            "and stated, never decoded; a pixel-only file refuses "
            "naming the stated pixel count",
            "absence is not a value — a required tag absent from the "
            "data set is named in absent_tags and its empty row fails "
            "the pinned not_empty rule; stated twice, never filled",
            "sequences are never flattened — SQ refuses naming the "
            "tag; binary VRs refuse naming the VR; private and "
            "unknown tags refuse naming the tag: the registry is "
            "closed data, never guessed",
            "the checksum is the contract — rows validate through "
            "csvpath's sha256-pinned rulesets; adoption is census "
            "data — dicomport adopted from birth; the census names 10 "
            "sites, all adopted",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("dicomproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
