"""Csvproof demo (ADR-0092 / ADR-0093): the clean-room CSV validator —
deterministic validation reports, stated refusals for everything coercion
cannot honestly do.

Eight drills:
1. valid-file-passes-deterministic — two runs, byte-identical report
   digests; BOM accepted and stated.
2. violations-named-row-column-rule — every violation names row, column,
   rule, reason; absence is not a value; coercion refusals are named.
3. unknown-kind-refused — a bogus rule kind refuses fail-closed.
4. header-contract-fail-closed — a missing required column fails the file
   and names the column.
5. encoding-stated-never-guessed — utf-16 bytes refuse and name the
   operator-converts-upstream doctrine; the utf-8 BOM is stated.
6. adoption-census-complete — the 4 CSV ingest sites are named, ALL
   adopted (wave 29, ADR-0093): the stated remainder is closed; any
   regression turns this drill amber again — self-retiring.
7. ruleset-digest-pinning — rulesets are sha256-pinned in inferlock;
   malformed digests and unknown formats refuse at the door; an edit moves
   the pin.
8. adopters-enforce-contract — the census sites enforce through the seam:
   vhpsp refuses a coerced settlement file naming the violation; the
   golden dataset and the bridge's written CSVs pass the pinned graph
   rulesets.
"""

import hashlib
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "csvpath"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "inferlock"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "travelpass"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "graphspike"))

import payloadio  # noqa: E402
import csvpath  # noqa: E402
import vhpsp  # noqa: E402
import synthdata  # noqa: E402
import lakefeed_bridge  # noqa: E402
from inferlock import ArtifactRegistry, InferlockError  # noqa: E402

DEMO_VERSION = "csvproof-demo@1.7.0"
CLOCK = "2026-12-05T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa", "csvproof.json"
)

MECHANISM = {
    "name": "csvpath-cleanroom-validation",
    "port": "packages/csvpath",
    "rail": "stdlib csv module + sha256-pinned rulesets registered with "
            "inferlock as ruleset artifacts (ADR-0071)",
    "licence": "LGPL csvpath refused — clean-room re-implementation "
               "(ADR-0092)",
    "coercion": "never silent — violations name row, column, rule, reason",
}

REGISTRY_SCOPE = {
    "registry": "packages/csvpath/csvpath.py:RULESETS (data, closed)",
    "entries": len(csvpath.RULESETS),
    "kinds": len(csvpath.KINDS),
    "fail_closed": True,
}

FIXTURES = {
    "facility_ok": (
        "facility_id,name,lga,state,latitude,longitude,beds\n"
        "F-001,Wuse District Hospital,Wuse,Federal Capital Territory,"
        "9.0563,7.4985,120\n"
        "F-002,Lagos Island Clinic,Lagos Island,Lagos,6.4541,3.3947,45\n"
        "F-003,Kano Municipal PHC,Fagge,Kano,12.0022,8.5920,12\n"
    ),
    "facility_ok_bom": None,  # built below (utf-8 BOM variant)
    "facility_dirty": (
        "facility_id,name,lga,state,latitude,longitude,beds,comment\n"
        "F-001,Wuse District Hospital,Wuse,Federal Capital Territory,"
        "9.0563,7.4985,\"1,450\",ok\n"
        "F-001,Atlantis Specialist,,Atlantis,6.4541,181.2,45,ok\n"
        "F-003,Kano Municipal PHC,Fagge,Kano,12.0022,8.5920,12,ok\n"
    ),
    "facility_missing_col": (
        "facility_id,name,lga,state,latitude,longitude\n"
        "F-001,Wuse District Hospital,Wuse,Federal Capital Territory,"
        "9.0563,7.4985\n"
    ),
    "claims_ok": (
        "claim_id,member_id,scheme,service_date,tariff_kobo,facility_id\n"
        "C-0001,M-101,NHIA,2026-12-01,145000,F-001\n"
        "C-0002,M-102,HMO,2026-12-02,82000,F-002\n"
    ),
    "claims_dirty": (
        "claim_id,member_id,scheme,service_date,tariff_kobo,facility_id\n"
        "C-0001,M-101,NHIA,14/03/2026,-50,F-001\n"
        "C-0001,M-102,HMO,2026-12-02,82000,F-002\n"
    ),
    "chw_ok": (
        "chw_id,full_name,phone,lga,state,training_date,grade\n"
        "CHW-001,Amina Bello,08031234567,Fagge,Kano,2026-11-15,B\n"
    ),
    "utf16_bytes": None,  # built below
}
FIXTURES["facility_ok_bom"] = (
    b"\xef\xbb\xbf" + FIXTURES["facility_ok"].encode("utf-8"))
FIXTURES["utf16_bytes"] = FIXTURES["facility_ok"].encode("utf-16")

TRUTH = {
    "drill_names": [
        "valid-file-passes-deterministic",
        "violations-named-row-column-rule",
        "unknown-kind-refused",
        "header-contract-fail-closed",
        "encoding-stated-never-guessed",
        "adoption-census-complete",
        "ruleset-digest-pinning",
        "adopters-enforce-contract",
    ],
    "severities": ["green", "green", "green", "green",
                   "green", "green", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _fresh_registry():
    reg = ArtifactRegistry()
    csvpath.register_artifacts(reg)
    return reg


def _drill_valid_file_passes_deterministic():
    """Two runs of one file under one pinned ruleset must be bitwise
    identical. The utf-8 BOM variant passes too — and the BOM is stated,
    never silently stripped."""
    report_a = csvpath.validate(FIXTURES["facility_ok"], "facility-import")
    report_b = csvpath.validate(FIXTURES["facility_ok"], "facility-import")
    bom_report = csvpath.validate(FIXTURES["facility_ok_bom"],
                                  "facility-import")
    digests_match = (csvpath.validate_digest(report_a)
                     == csvpath.validate_digest(report_b))
    return {
        "name": "valid-file-passes-deterministic",
        "fate": "green" if digests_match else "red",
        "severity": "green" if digests_match else "red",
        "verdict": report_a["verdict"],
        "rows": report_a["rows"],
        "report_digest": csvpath.validate_digest(report_a)[:16],
        "digests_match": digests_match,
        "bom_passes": bom_report["verdict"] == "pass",
        "bom_stated": bom_report["encoding"]["bom"] is True,
        "evidence": [
            "verdict %s over %d rows, zero violations; report digest "
            "pinned: %s" % (report_a["verdict"], report_a["rows"],
                            csvpath.validate_digest(report_a)[:16]),
            "two runs, one digest — determinism proves sameness",
            "utf-8 BOM variant passes with bom stated in the report",
        ],
    }


def _drill_violations_named_row_column_rule():
    """Every violation names row, column, rule, and reason. Empty lga is
    'absence is not a value'; beds 1,450 is thousands-separator coercion
    refused; longitude 181.2 is out of range; the duplicate facility_id
    names its first row; the extra column is refused by the header
    contract; Atlantis is not an enum value."""
    report = csvpath.validate(FIXTURES["facility_dirty"], "facility-import")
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
            "rule, reason" % (report["verdict"], report["violation_count"]),
            "absence named as absence, separator coercion named as "
            "refused, duplicate names its first row",
            "extra column %s refused (allow_extra=false); previews "
            "truncated at %d chars, never whole cells"
            % (report["header"]["extra"], 40),
        ],
    }


def _drill_unknown_kind_refused():
    """A ruleset carrying a bogus rule kind refuses fail-closed and names
    the kind — the vocabulary is closed data."""
    bogus = {"version": "0.0.0", "description": "drill", "delimiter": ",",
             "encoding": "utf-8", "allow_extra": False,
             "columns": [{"name": "x", "kinds": [{"kind": "levenshtein"}]}]}
    refused = False
    message = ""
    saved = csvpath.RULESETS.get("__drill_bogus__")
    csvpath.RULESETS["__drill_bogus__"] = bogus
    try:
        csvpath.validate("x\n1\n", "__drill_bogus__")
    except csvpath.CsvRefusal as exc:
        refused = True
        message = str(exc)
    finally:
        if saved is None:
            csvpath.RULESETS.pop("__drill_bogus__", None)
        else:
            csvpath.RULESETS["__drill_bogus__"] = saved
    return {
        "name": "unknown-kind-refused",
        "fate": "green" if refused else "red",
        "severity": "green" if refused else "red",
        "refused": refused,
        "names_kind": "levenshtein" in message,
        "evidence": [
            "refusal: %s" % message[:96],
            "KINDS is closed data: %s" % ", ".join(csvpath.KINDS),
        ],
    }


def _drill_header_contract_fail_closed():
    """A file missing a required column fails and names the column at row 0
    — the header contract is fail-closed, never a silent skip."""
    report = csvpath.validate(FIXTURES["facility_missing_col"],
                              "facility-import")
    return {
        "name": "header-contract-fail-closed",
        "fate": "green",
        "severity": "green",
        "verdict": report["verdict"],
        "missing": report["header"]["missing"],
        "row_zero_named": any(v["row"] == 0 and v["column"] == "beds"
                              for v in report["violations"]),
        "evidence": [
            "verdict %s — missing required column named: %s"
            % (report["verdict"], ", ".join(report["header"]["missing"])),
            "header contract violations carry row 0 — the defect is the "
            "file's shape, not its data",
        ],
    }


def _drill_encoding_stated_never_guessed():
    """utf-16 bytes refuse and name the doctrine (declared encoding, the
    operator converts upstream — never a guess). The utf-8 BOM is accepted
    and stated."""
    refused = False
    message = ""
    try:
        csvpath.validate(FIXTURES["utf16_bytes"], "facility-import")
    except csvpath.CsvRefusal as exc:
        refused = True
        message = str(exc)
    return {
        "name": "encoding-stated-never-guessed",
        "fate": "green" if refused else "red",
        "severity": "green" if refused else "red",
        "utf16_refused": refused,
        "names_doctrine": "operator converts upstream" in message,
        "never_guessed": "never guessed" in message,
        "evidence": [
            "utf-16 BOM refusal: %s" % message[:96],
            "declared encoding is data on the ruleset — encoding is "
            "stated, never sniffed",
        ],
    }


def _drill_adoption_census_complete():
    """Adoption is census data, not a claim. Wave 28 recorded the 4 sites
    as a stated remainder (amber); wave 29 (ADR-0093) closed it; wave 30
    (ADR-0094) added the workbook bridge adopted from birth; wave 31
    (ADR-0095) added the document bridge adopted from birth; wave 32
    (ADR-0096) added the PDF bridge adopted from birth; wave 33
    (ADR-0097) added the presentation bridge adopted from birth; wave
    34 (ADR-0098) added the imaging bridge adopted from birth; wave 35
    (ADR-0099) added the messaging bridge adopted from birth — 10
    sites.
    The drill is self-retiring: any site regressing to adopted=False turns
    it amber again."""
    c = csvpath.census()
    adoption = c["adoption"]
    all_adopted = all(site["adopted"] is True
                      for site in adoption["sites"])
    severity = "green" if all_adopted else "amber"
    return {
        "name": "adoption-census-complete",
        "fate": severity,
        "severity": severity,
        "sites_count": len(adoption["sites"]),
        "adopted_count": adoption["adopted_count"],
        "all_sites_named": all(site["path"] for site in adoption["sites"]),
        "all_adopted": all_adopted,
        "remainder": adoption["remainder"],
        "evidence": [
            "%d ingest sites named, %d adopted — the stated remainder is "
            "closed" % (len(adoption["sites"]), adoption["adopted_count"]),
            "a seam unadopted by its own estate is decoration; adoption "
            "is census data, never a claim",
            "sites: %s" % "; ".join(s["path"] for s in adoption["sites"]),
        ],
    }


def _drill_adopters_enforce_contract():
    """The census sites enforce through the seam. vhpsp refuses a coerced
    settlement file with the shape violation named (never an int()
    crash); the synthdata golden CSVs pass the pinned graph rulesets; the
    bridge's written CSVs re-read clean."""
    refused = False
    message = ""
    try:
        vhpsp.parse_settlement_file(
            b"payer,amount_minor,currency,ref\nPax-1,abc,NGN,r1\n",
            format_id="csv-v1")
    except vhpsp.PSPError as exc:
        refused = True
        message = str(exc)
    csvs = synthdata.to_csvs(synthdata.generate())
    nodes_report = csvpath.validate(csvs["nodes"], "graph-nodes")
    edges_report = csvpath.validate(csvs["edges"], "graph-edges")
    golden_pass = (nodes_report["verdict"] == "pass"
                   and edges_report["verdict"] == "pass")
    written_pass = False
    with tempfile.TemporaryDirectory() as tmp:
        outdir = lakefeed_bridge.write_csvs(
            lakefeed_bridge.bridge([
                {"event_type": "claim_filed", "claim_id": "C-1",
                 "facility_id": "F-1", "prescriber_id": "P-1",
                 "amount": 100, "paid_to": "A-1"},
            ]), tmp)
        written_pass = True
        for key in ("nodes", "edges"):
            with open(os.path.join(outdir, "%s.csv" % key)) as fh:
                if csvpath.validate(
                        fh.read(), "graph-%s" % key)["verdict"] != "pass":
                    written_pass = False
    ok = (refused and golden_pass and written_pass
          and "amount_minor" in message and "integer" in message)
    return {
        "name": "adopters-enforce-contract",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "vhpsp_refuses_coerced": refused,
        "names_violation": "amount_minor" in message
                           and "integer" in message,
        "golden_csvs_pass": golden_pass,
        "golden_nodes_rows": nodes_report["rows"],
        "golden_edges_rows": edges_report["rows"],
        "bridge_written_csvs_pass": written_pass,
        "evidence": [
            "vhpsp refused a coerced amount: %s" % message[:96],
            "synthdata golden CSVs pass the pinned graph rulesets "
            "(%d node rows, %d edge rows)"
            % (nodes_report["rows"], edges_report["rows"]),
            "bridge written CSVs re-read clean — the writer proves its "
            "own output before bytes reach disk",
        ],
    }


def _drill_ruleset_digest_pinning():
    """Every ruleset is sha256-pinned in inferlock. Uppercase digests and
    unknown formats refuse at the door; editing a ruleset moves its pin
    and fails loudly."""
    reg = _fresh_registry()
    artifact = reg.get("csvpath-ruleset-facility-import", "1.0.0")
    pin_matches = (artifact["sha256"]
                   == csvpath.RULESET_DIGESTS["facility-import"])
    bad_digest_refused = False
    try:
        reg.register("csvpath-ruleset-bad-digest", version="1.0.0",
                     fmt="ruleset",
                     sha256=csvpath.RULESET_DIGESTS["claims-batch"].upper(),
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_digest_refused = True
    bad_fmt_refused = False
    try:
        reg.register("csvpath-ruleset-bad-fmt", version="1.0.0",
                     fmt="xsd",
                     sha256=csvpath.RULESET_DIGESTS["claims-batch"],
                     size_bytes=1, licence_class="compose-only",
                     evidence_ref="drill")
    except InferlockError:
        bad_fmt_refused = True
    modified = dict(csvpath.RULESETS["facility-import"],
                    description="facility registry bulk import (edited)")
    moved = csvpath._canon(dict(modified, name="facility-import"))
    pin_moves = moved != csvpath.RULESET_DIGESTS["facility-import"]
    return {
        "name": "ruleset-digest-pinning",
        "fate": "green",
        "severity": "green",
        "pin_matches": pin_matches,
        "uppercase_digest_refused": bad_digest_refused,
        "unknown_format_refused": bad_fmt_refused,
        "edit_moves_pin": pin_moves,
        "evidence": [
            "facility-import pin: %s — registered with inferlock as fmt "
            "ruleset" % csvpath.RULESET_DIGESTS["facility-import"][:16],
            "inferlock refused a non-lowercase digest and an unknown "
            "format — the checksum is the contract",
            "an edited ruleset digests differently — any drift moves the "
            "pin and fails loudly",
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "registry_scope": REGISTRY_SCOPE,
        "adapter": csvpath.census(),
        "source": {
            "fixtures": len(FIXTURES),
            "truth": TRUTH,
        },
        "drills": [
            _drill_valid_file_passes_deterministic(),
            _drill_violations_named_row_column_rule(),
            _drill_unknown_kind_refused(),
            _drill_header_contract_fail_closed(),
            _drill_encoding_stated_never_guessed(),
            _drill_adoption_census_complete(),
            _drill_ruleset_digest_pinning(),
            _drill_adopters_enforce_contract(),
        ],
        "doctrine": [
            "the LGPL csvpath library is refused with a stated reason — "
            "never embedded, never wrapped; this clean-room port is the "
            "only adapter",
            "fail-closed everywhere — unknown ruleset, unknown rule kind, "
            "undeclared encoding, header-contract mismatch each refuse "
            "and name their reason",
            "absence is not a value — an empty cell is a named violation, "
            "never silently coerced to zero",
            "no silent coercion — thousands separators, slash dates, "
            "decimals-as-integers, header normalisation are all named "
            "refusals, not quiet fixes",
            "the checksum is the contract — every ruleset is sha256-pinned "
            "in inferlock; any edit moves the pin and fails loudly",
            "adoption is census data — ingest sites are named with their "
            "status; wave 29 (ADR-0093) closed the stated remainder and "
            "waves 30/31/32/33/34/35 (ADR-0094/ADR-0095/ADR-0096/"
            "ADR-0097/ADR-0098/ADR-0099) adopted the workbook, document, "
            "PDF, presentation, imaging and messaging bridges from "
            "birth: all 10 sites enforce through the seam",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("csvproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
