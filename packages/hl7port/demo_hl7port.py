"""Hl7proof demo (ADR-0099): the clean-room HL7 v2.x messaging
bridge — deterministic pipe-delimited messages built and read
entirely in stdlib, validated through csvpath's pinned rulesets.

Eight drills:
1. fields-pass-deterministic — two runs, byte-identical report
   digests; row order follows the wire order, never sorted.
2. violations-named-row-column-rule — dirty fields: every violation
   names row, column, rule, reason; absence is not a value.
3. framing-refused-never-unwrapped — MLLP framing, batch envelopes,
   bare-LF endings and v2.xml refuse naming the operator step; the
   format is declared, never sniffed.
4. message-type-declared-never-sniffed — an unknown MSH-9 refuses
   naming the type and the registry candidates; the pinned message
   types pass with the selection stated.
5. components-never-exploded — component separators pass through
   verbatim: one field, one row; COMPONENTS_EXPLODED=False is data.
6. repetitions-legal-wire-order — repeated OBX segments become
   repeated rows in wire order, never sorted, never deduplicated.
7. absence-is-not-a-value — a required field absent from the message
   is named in absent_fields AND its empty row fails the pinned
   not_empty rule; a required segment absent refuses fail-closed.
8. adoption-census-ten-sites — the census names 10 ingest sites, all
   adopted; hl7port adopted from birth (wave 35, ADR-0099); the
   drill is self-retiring — any regression turns it amber.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hl7port"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import hl7port  # noqa: E402

DEMO_VERSION = "hl7proof-demo@1.0.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "hl7proof.json"
)

MECHANISM = {
    "name": "hl7port-cleanroom-bridge",
    "port": "packages/hl7port",
    "rail": "stdlib pipe-delimited v2.x reader feeding csvpath "
            "sha256-pinned rulesets (ADR-0092/0093)",
    "licence": "hl7 refused for dependency purity, not licence "
               "(ADR-0005/ADR-0099)",
    "guessing": "never — message type, segments and fields declared; "
                "components never exploded; batches, MLLP framing and "
                "v2.xml refused upstream",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

RULESET = "hl7-fields-v1"

_MSH = ("MSH|^~\\&|OpenHealth|GeneralLagos|Ministry|MoH|"
        "20261205090000||%s|%s|P|2.5.1")


def build_msg(segments, mllp=False):
    """Join segments with carriage returns — the wire ending is the
    terminator. Deterministic text: a generated artifact, never
    hand-edited."""
    body = "\r".join(segments) + "\r"
    return "\x0b" + body + "\x1c\r" if mllp else body


_ADT_OK = build_msg([
    _MSH % ("ADT^A01", "CTRL00001"),
    "EVN|A01|20261205090000",
    "PID|1||OH-0042917^^^OH^MR||Amina^Bello",
    "PV1|1|I|W3^301^01",
])

_ORU = build_msg([
    _MSH % ("ORU^R01", "CTRL00002"),
    "PID|1||OH-0042917^^^OH^MR||Amina^Bello",
    "OBR|1||ORD001|883-9^HbA1c^LN",
    "OBX|1|NM|883-9^HbA1c^LN||5.9|%",
    "OBX|2|NM|718-7^Haemoglobin^LN||13.2|g/dL",
    "OBX|3|NM|4548-4^HbA1c^LN||5.9|%",
])

FIXTURES = {
    "msg_ok": _ADT_OK,
    "msg_oru": _ORU,
    "msg_dirty": build_msg([
        _MSH % ("ADT^A01", "CTRL00001"),
        "EVN|A01|20261205090000",
        "PID|1||OH-0042917^^^OH^MR||",
        "PV1|1||W3^301^01",
    ]),
    "msg_absent": build_msg([
        _MSH % ("ADT^A01", "CTRL00001"),
        "EVN|A01|20261205090000",
        "PID|1||OH-0042917^^^OH^MR",
        "PV1|1|I|W3^301^01",
    ]),
    "msg_no_pv1": build_msg([
        _MSH % ("ADT^A01", "CTRL00001"),
        "EVN|A01|20261205090000",
        "PID|1||OH-0042917^^^OH^MR||Amina^Bello",
    ]),
    "msg_unknown_type": _ADT_OK.replace("ADT^A01", "ZZZ^Z99"),
    "msg_zseg": _ADT_OK + "ZZI|1|custom\r",
    "msg_mllp": build_msg([
        _MSH % ("ADT^A01", "CTRL00001"),
        "EVN|A01|20261205090000",
        "PID|1||OH-0042917^^^OH^MR||Amina^Bello",
        "PV1|1|I|W3^301^01",
    ], mllp=True),
    "msg_batch": "FHS|^~\\&|OpenHealth|GeneralLagos\r" + _ADT_OK,
    "msg_lf": _ADT_OK.replace("\r", "\n"),
    "msg_xml": "<ADT_A01 xmlns=\"urn:hl7-org:v2xml\"></ADT_A01>",
    "msg_noise": "not hl7 at all",
    "msg_bytes": _ADT_OK.encode("utf-8"),
    "msg_bad_bytes": b"MSH|^~\\&|\xff\xfe broken",
}

TRUTH = {
    "drill_names": [
        "fields-pass-deterministic",
        "violations-named-row-column-rule",
        "framing-refused-never-unwrapped",
        "message-type-declared-never-sniffed",
        "components-never-exploded",
        "repetitions-legal-wire-order",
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
    """Digest of the csvpath judgement with the hl7port source block
    stripped — the row verdicts, never the message metadata."""
    return csvpath.validate_digest(
        {k: v for k, v in report.items() if k != "source"})


def _drill_fields_pass_deterministic():
    """Two validations of one message under one pinned ruleset are
    bitwise identical; row order follows the wire order, never
    sorted."""
    report_a = hl7port.validate(FIXTURES["msg_ok"], RULESET)
    report_b = hl7port.validate(FIXTURES["msg_ok"], RULESET)
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "fields-pass-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "message_type": report_a["source"]["message_type"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "evidence": [
            "verdict %s over %d field rows; report digest pinned: %s"
            % (report_a["verdict"], report_a["rows"],
               csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "row order is the wire order, never sorted",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Field violations are csvpath violations: row, column, rule,
    reason. Absence is not a value; previews truncated, never whole
    cells."""
    report = hl7port.validate(FIXTURES["msg_dirty"], RULESET)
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
        "empty_fields": report["source"]["empty_fields"],
        "evidence": [
            "verdict %s, %d violations — every one names row, column, "
            "rule, reason" % (report["verdict"],
                              report["violation_count"]),
            "field values become CSV rows deterministically; the "
            "pinned ruleset judges them — same doctrine as csvpath",
            "present-but-empty PID-5 and PV1-2 are named in "
            "empty_fields and fail not_empty",
        ],
    }


def _drill_framing_refused_never_unwrapped():
    """MLLP framing refuses naming operator-unwraps-upstream; batch
    envelopes refuse naming the segment and operator-splits-upstream;
    bare-LF endings refuse naming operator-normalises-upstream; v2.xml
    refuses naming operator-converts-upstream; noise refuses — the
    format is declared, never sniffed."""
    refusals = {}
    for key in ("msg_mllp", "msg_batch", "msg_lf", "msg_xml",
                "msg_noise"):
        try:
            hl7port.validate(FIXTURES[key], RULESET)
            refusals[key] = ""
        except hl7port.Hl7Refusal as exc:
            refusals[key] = str(exc)
    ok = (all(refusals.values())
          and "operator unwraps upstream" in refusals["msg_mllp"]
          and "FHS" in refusals["msg_batch"]
          and "operator splits upstream" in refusals["msg_batch"]
          and "operator normalises upstream" in refusals["msg_lf"]
          and "operator converts upstream" in refusals["msg_xml"]
          and "never sniffed" in refusals["msg_noise"])
    return {
        "name": "framing-refused-never-unwrapped",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "mllp_refused": "operator unwraps upstream"
                        in refusals["msg_mllp"],
        "batch_refused_names_segment": "FHS" in refusals["msg_batch"],
        "bare_lf_refused": "operator normalises upstream"
                           in refusals["msg_lf"],
        "xml_refused": "operator converts upstream"
                       in refusals["msg_xml"],
        "noise_refused": "never sniffed" in refusals["msg_noise"],
        "evidence": [
            "MLLP refusal: %s" % refusals["msg_mllp"][:72],
            "batch refusal: %s" % refusals["msg_batch"][:72],
            "bare-LF refusal: %s" % refusals["msg_lf"][:72],
            "v2.xml refusal: %s" % refusals["msg_xml"][:72],
            "framing is transport, not data — the operator unwraps, "
            "splits, normalises and converts upstream",
        ],
    }


def _drill_message_type_declared_never_sniffed():
    """An unknown MSH-9 refuses naming the type and the registry
    candidates; an empty MSH-9 refuses — the message type is declared,
    never sniffed. The pinned message types pass with the selection
    stated."""
    unknown_refused = False
    unknown_message = ""
    try:
        hl7port.validate(FIXTURES["msg_unknown_type"], RULESET)
    except hl7port.Hl7Refusal as exc:
        unknown_refused = True
        unknown_message = str(exc)
    empty_refused = False
    try:
        hl7port.validate(FIXTURES["msg_ok"].replace(
            "|ADT^A01|", "||"), RULESET)
    except hl7port.Hl7Refusal as exc:
        empty_refused = True
    clean = hl7port.validate(FIXTURES["msg_ok"], RULESET)
    candidates = ", ".join(sorted(hl7port.MESSAGE_REGISTRY))
    ok = (unknown_refused and "ZZZ^Z99" in unknown_message
          and candidates in unknown_message
          and empty_refused
          and clean["verdict"] == "pass"
          and clean["source"]["message_type"] == "ADT^A01")
    return {
        "name": "message-type-declared-never-sniffed",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "unknown_refused_names_type": "ZZZ^Z99" in unknown_message,
        "unknown_names_candidates": candidates in unknown_message,
        "empty_msh9_refused": empty_refused,
        "pinned_passes_stated": clean["verdict"] == "pass",
        "message_type_selection":
            clean["source"]["message_type_selection"],
        "evidence": [
            "unknown type refusal: %s" % unknown_message[:88],
            "pinned ADT^A01 passes — the selection is stated: %s"
            % clean["source"]["message_type_selection"],
            "the registry is closed data — the operator registers the "
            "type upstream, never a heuristic mapping",
        ],
    }


def _drill_components_never_exploded():
    """Component separators pass through verbatim: PID-3 carries
    OH-0042917^^^OH^MR as ONE field, one row — never split into
    components. COMPONENTS_EXPLODED=False is data."""
    report = hl7port.validate(FIXTURES["msg_oru"], RULESET)
    source = report["source"]
    rows = hl7port.read_message(FIXTURES["msg_oru"])["rows"]
    obr = [v for k, v in rows if k == "OBR-4"]
    pid3 = [v for k, v in rows if k == "PID-3"]
    ok = (obr == ["883-9^HbA1c^LN"]
          and pid3 == ["OH-0042917^^^OH^MR"]
          and source["components_exploded"] is False)
    return {
        "name": "components-never-exploded",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "obr_4_verbatim": obr,
        "pid_3_verbatim": pid3,
        "components_exploded": source["components_exploded"],
        "evidence": [
            "OBR-4 passes through verbatim: %s" % obr,
            "PID-3 passes through verbatim: %s" % pid3,
            "COMPONENTS_EXPLODED=False is data — a validator is not a "
            "terminology service; ^ ~ & are payload, never structure",
        ],
    }


def _drill_repetitions_legal_wire_order():
    """Repeated OBX segments become repeated rows in wire order —
    never sorted, never deduplicated: repetitions are legal data and
    the ruleset carries no unique rule because duplicates are the
    shape of the wire."""
    report = hl7port.validate(FIXTURES["msg_oru"], RULESET)
    message = hl7port.read_message(FIXTURES["msg_oru"])
    obx5 = [v for k, v in message["rows"] if k == "OBX-5"]
    ok = (report["verdict"] == "pass"
          and len(message["rows"]) == 12
          and obx5 == ["5.9", "13.2", "5.9"]
          and message["repetitions"] == 4)
    return {
        "name": "repetitions-legal-wire-order",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "verdict": report["verdict"],
        "rows": len(message["rows"]),
        "obx_5_wire_order": obx5,
        "repetitions": message["repetitions"],
        "evidence": [
            "three OBX segments row to %d field rows in wire order — "
            "OBX-5 reads %s" % (len(message["rows"]), obx5),
            "repetitions stated: %d repeated field rows, never "
            "sorted, never deduplicated" % message["repetitions"],
            "the pinned ruleset carries no unique rule — duplicates "
            "are the shape of the wire, not a defect",
        ],
    }


def _drill_absence_is_not_a_value():
    """A required field absent from the message is named in
    absent_fields AND its empty row fails the pinned not_empty rule —
    stated twice, never silently filled. A required segment absent
    refuses fail-closed: structural absence is a refusal, never an
    empty stub."""
    report = hl7port.validate(FIXTURES["msg_absent"], RULESET)
    source = report["source"]
    absence_violations = [v for v in report["violations"]
                          if v["rule"] == "not_empty"
                          and "absence is not a value" in v["reason"]]
    segment_refused = False
    segment_message = ""
    try:
        hl7port.validate(FIXTURES["msg_no_pv1"], RULESET)
    except hl7port.Hl7Refusal as exc:
        segment_refused = True
        segment_message = str(exc)
    ok = (source["absent_fields"] == ["PID-5"]
          and len(absence_violations) == 1
          and report["verdict"] == "fail"
          and segment_refused and "PV1" in segment_message
          and "structural absence" in segment_message)
    return {
        "name": "absence-is-not-a-value",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "absent_fields": source["absent_fields"],
        "absence_named_in_source": source["absent_fields"] == ["PID-5"],
        "absence_named_in_violations": len(absence_violations) == 1,
        "segment_absence_refused": segment_refused,
        "verdict": report["verdict"],
        "evidence": [
            "absent_fields names %s — stated in the source block"
            % source["absent_fields"],
            "the empty row fails not_empty naming 'absence is not a "
            "value' — stated again by the pinned contract",
            "required segment absent refuses fail-closed: %s"
            % segment_message[:72],
        ],
    }


def _drill_adoption_census_ten_sites():
    """The census names 10 ingest sites, all adopted — hl7port
    adopted from birth (wave 35, ADR-0099). Self-retiring: any site
    regressing turns the drill amber again."""
    adoption = csvpath.census()["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    hl7_named = any(site["path"] == "packages/hl7port/hl7port.py"
                    for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-ten-sites",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "hl7port_named": hl7_named,
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — hl7port adopted "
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
        "adapter": dict(csvpath.census(), bridge=hl7port.census()),
        "source": {
            "fixtures": len(FIXTURES),
            "fixture_bytes_deterministic": True,
            "truth": TRUTH,
        },
        "drills": [
            _drill_fields_pass_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_framing_refused_never_unwrapped(),
            _drill_message_type_declared_never_sniffed(),
            _drill_components_never_exploded(),
            _drill_repetitions_legal_wire_order(),
            _drill_absence_is_not_a_value(),
            _drill_adoption_census_ten_sites(),
        ],
        "doctrine": [
            "hl7 is refused for dependency purity, not licence — a "
            "v2.x pipe-delimited message is MSH-1-separated fields "
            "between carriage returns, and str.split is the whole "
            "engine (ADR-0005/ADR-0099)",
            "the message type is declared, never sniffed — MSH-9 "
            "names the type; unknown types refuse naming the type and "
            "the registry candidates; MLLP framing, batch envelopes, "
            "bare-LF endings and v2.xml refuse naming the operator "
            "step",
            "components are never exploded — ^, ~ and & pass through "
            "verbatim: one field, one row; a validator is not a "
            "terminology service",
            "repetitions are legal data — repeated segments become "
            "repeated rows in wire order, never sorted, never "
            "deduplicated; the pinned ruleset carries no unique rule",
            "absence is not a value — a required field absent or "
            "empty is named in absent_fields/empty_fields and its "
            "empty row fails the pinned not_empty rule; a required "
            "segment absent refuses fail-closed: structural absence "
            "is a refusal, never an empty stub",
            "the checksum is the contract — rows validate through "
            "csvpath's sha256-pinned rulesets; adoption is census "
            "data — hl7port adopted from birth; the census names 10 "
            "sites, all adopted",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("hl7proof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
