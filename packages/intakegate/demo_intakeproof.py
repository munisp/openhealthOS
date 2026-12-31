"""IntakeProof demo (ADR-0133): intakegate's intake accounting
rail. A pipeline can lose entire groups of patients without a
change in the final count — every source item carries a DECLARED
disposition from a four-eyes closed set, duplicates link and
never double-vote, exceptions are NAMED by source id, and a
count that does not reconcile refuses. Live connector quarantine
is stated unverified.

Eight drills:
1. dispositions-are-closed-four-eyes-data
2. every-item-accounted-no-silent-drops
3. duplicates-link-never-double-vote
4. exceptions-named-by-source-id
5. identity-holds-never-auto-merge
6. live-connector-quarantine-unverified (amber)
7. adoption-real-docintel-intake-accounting-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "intakegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "docintel"))

import payloadio  # noqa: E402
import intakegate  # noqa: E402
import docintel  # noqa: E402

DEMO_VERSION = "intakeproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "intakeproof.json")

MECHANISM = {
    "name": "intakegate-intake-accounting",
    "port": "packages/intakegate",
    "engine": "stdlib-exact — deterministic DECLARED dispositions; "
              "every item accounted or the discrepancy is named",
    "pattern": "record, account, name the exceptions — a lost "
               "item is a loud refusal, never a quiet count",
    "adopted_by": "docintel intake-accounting-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "dispositions-are-closed-four-eyes-data",
        "every-item-accounted-no-silent-drops",
        "duplicates-link-never-double-vote",
        "exceptions-named-by-source-id",
        "identity-holds-never-auto-merge",
        "live-connector-quarantine-unverified",
        "adoption-real-docintel-intake-accounting-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _scenario():
    def item(sid, disp, **kw):
        base = {"source_id": sid, "facility": "lagos-university-th",
                "format": "pdf", "disposition": disp}
        base.update(kw)
        return base
    return [item("D1", "accepted"), item("D3", "accepted"),
            item("D4", "accepted"),
            item("D2", "duplicate", evidence_ref="D1"),
            item("D5", "identity-hold")]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_dispositions_closed_four_eyes():
    refusals = []
    try:
        intakegate.get_disposition("shredded")
        refusals.append(None)
    except intakegate.IntakeError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(intakegate.DISPOSITIONS)
    ghost["shredded"] = {"name": "s", "ratified_by": ("one",)}
    try:
        intakegate.get_disposition("shredded", ghost)
        refusals.append(None)
    except intakegate.IntakeError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in intakegate.DISPOSITIONS.values()))
    return {"name": "dispositions-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "dispositions": sorted(intakegate.DISPOSITIONS),
            "refusals": refusals,
            "evidence": [
                "an unknown disposition refuses naming candidates",
                "an unratified disposition refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_every_item_accounted():
    rep = intakegate.intake_report(_scenario(), reporter="ink-bola",
                                   auditor="ink-chidi")
    reconciles = sum(rep["counts"].values()) == rep["total"] == 5
    empty_refusal = None
    try:
        intakegate.intake_report([], reporter="a", auditor="b")
    except intakegate.IntakeError as exc:
        empty_refusal = str(exc)
    good = reconciles and rep["explained"] and empty_refusal
    return {"name": "every-item-accounted-no-silent-drops",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "total": rep["total"], "counts": rep["counts"],
            "evidence": [
                "the five receipts reconcile exactly — nothing "
                "entered or left the manifest silently",
                "an empty manifest refuses: absence is not a value"]}


def _drill_duplicates_link_never_double_vote():
    rep = intakegate.intake_report(_scenario(), reporter="ink-bola",
                                   auditor="ink-chidi")
    bare_refusal = None
    try:
        intakegate.record_item({"source_id": "D2", "facility": "f",
                                "format": "pdf",
                                "disposition": "duplicate"})
    except intakegate.IntakeError as exc:
        bare_refusal = str(exc)
    good = (rep["duplicate_links"] == {"D2": "D1"}
            and rep["accepted"] == 3 and bare_refusal)
    return {"name": "duplicates-link-never-double-vote",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "duplicate_links": rep["duplicate_links"],
            "evidence": [
                "D2 points at D1's evidence — a copied statement "
                "never earns a second vote",
                "a duplicate without its original refuses"]}


def _drill_exceptions_named():
    rep = intakegate.intake_report(_scenario(), reporter="ink-bola",
                                   auditor="ink-chidi")
    good = sorted(rep["exceptions"]) == ["D2", "D5"]
    return {"name": "exceptions-named-by-source-id",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "exceptions": rep["exceptions"],
            "evidence": [
                "the two non-accepted items are named D2 and D5 — "
                "discrepancies are explained before publication"]}


def _drill_identity_holds_never_merge():
    refusal = None
    try:
        intakegate.record_item({"source_id": "D5", "facility": "f",
                                "format": "pdf",
                                "disposition": "identity-hold",
                                "merged": True})
    except intakegate.IntakeError as exc:
        refusal = str(exc)
    good = bool(refusal)
    return {"name": "identity-holds-never-auto-merge",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "two patients sharing a name and birth date stay "
                "separate until a named human resolves them"]}


def _drill_live_connector_quarantine_unverified():
    return {"name": "live-connector-quarantine-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "live FHIR/S3 connector quarantine behavior is not "
                "independently verified in this environment — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = docintel.intake_accounting_report()
    good = (rep["engine"] == "intakegate:" + intakegate.VERSION
            and rep["total"] == 5 and rep["accepted"] == 3
            and sorted(rep["exceptions"]) == ["D2", "D5"])
    return {"name": "adoption-real-docintel-intake-accounting-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "docintel computes its intake accounting THROUGH "
                "intakegate — adopted from birth, not decoration"]}


def _drill_census():
    c = intakegate.census()
    good = (c["disposition_count"] == 5
            and not any(c["posture"].values())
            and c["adopters"] == ["packages/docintel"])
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_dispositions_closed_four_eyes,
    _drill_every_item_accounted,
    _drill_duplicates_link_never_double_vote,
    _drill_exceptions_named,
    _drill_identity_holds_never_merge,
    _drill_live_connector_quarantine_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "every source item is accounted — a lost item is a refusal",
    "dispositions are four-eyes closed data, never prose",
    "a duplicate links and never votes twice",
    "identity holds wait for a named human",
    "discrepancies are NAMED before publication",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": intakegate.census(),
            "source": {"truth": TRUTH},
            "drills": [d() for d in DRILLS],
            "doctrine": DOCTRINE,
            "self_integrity": {"contract": "compact"}}
    return _stamp(body)


def main():
    payload = run_demo()
    payloadio.write_text(OUT, json.dumps(payload, indent=2,
                                         sort_keys=True) + "\n")
    return payload


if __name__ == "__main__":
    main()
