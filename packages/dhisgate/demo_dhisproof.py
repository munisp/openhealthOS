"""DhisProof demo (ADR-0147): dhisgate's DHIS2 aggregate
export rail. Org units and data elements are closed four-eyes
data; periods are pinned YYYYMM data; an unmapped indicator
REFUSES NAMED; the dataValueSet is byte-identical across
input order. Live DHIS2 server fidelity is stated unverified.

Eight drills:
1. registries-are-closed-four-eyes-data
2. period-is-pinned-data
3. unmapped-indicator-refuses-named
4. export-is-deterministic-byte-identical
5. verification-is-four-eyes
6. live-dhis2-server-unverified (amber)
7. adoption-real-lakehouse-dhis2-export-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dhisgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lakehouse"))

import payloadio  # noqa: E402
import dhisgate  # noqa: E402
import lakehouse  # noqa: E402

DEMO_VERSION = "dhisproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "dhisproof.json")

RECORDS = [{"indicator": "anc-1st-contact", "count": 42},
           {"indicator": "tb-cases-notified", "count": 14}]

MECHANISM = {
    "name": "dhisgate-pinned-export",
    "port": "packages/dhisgate",
    "engine": "stdlib-exact — closed registries, pinned "
              "periods, canonical row order",
    "pattern": "declare, map, export — an unmapped indicator "
               "is named, never absorbed",
    "adopted_by": "lakehouse dhis2-export-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "registries-are-closed-four-eyes-data",
        "period-is-pinned-data",
        "unmapped-indicator-refuses-named",
        "export-is-deterministic-byte-identical",
        "verification-is-four-eyes",
        "live-dhis2-server-unverified",
        "adoption-real-lakehouse-dhis2-export-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_registries_closed():
    ou = dhisgate.get_org_unit("lagos-phc-001")
    de = dhisgate.get_data_element("anc-1st-contact")
    refusal = None
    try:
        dhisgate.get_org_unit("abuja-phc-999")
    except dhisgate.DhisError as exc:
        refusal = str(exc)
    good = (len(ou["ratified_by"]) >= 2 and de["uid"]
            == "DE-ANC-001" and refusal is not None
            and "abuja-phc-999" in refusal)
    return {"name": "registries-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "org units and data elements are closed "
                "four-eyes data — an unknown unit refuses "
                "NAMING candidates"]}


def _drill_period_pinned():
    refusals = []
    for bad in ("2026-01", "latest", "202613"):
        try:
            dhisgate.export(RECORDS, bad, "lagos-phc-001")
        except dhisgate.DhisError as exc:
            refusals.append(bad in str(exc))
    good = len(refusals) == 3 and all(refusals)
    return {"name": "period-is-pinned-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "evidence": [
                "'latest' and malformed periods refuse NAMED — "
                "a period is YYYYMM data, never prose"]}


def _drill_unmapped_refuses():
    refusal = None
    try:
        dhisgate.export([{"indicator": "vibes", "count": 1}],
                        "202601", "lagos-phc-001")
    except dhisgate.DhisError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "unmapped-indicator-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "an unmapped indicator refuses NAMED — the "
                "export never absorbs what it cannot map"]}


def _drill_export_deterministic():
    a = dhisgate.export(RECORDS, "202601", "lagos-phc-001")
    b = dhisgate.export(list(reversed(RECORDS)), "202601",
                        "lagos-phc-001")
    good = a["export_digest"] == b["export_digest"]
    return {"name": "export-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "export_digest": a["export_digest"],
            "replay_identical": good,
            "evidence": [
                "reversed input yields a byte-identical digest "
                "— the checksum is the contract"]}


def _drill_verification_four_eyes():
    out = dhisgate.export(RECORDS, "202601", "lagos-phc-001")
    refusal = None
    try:
        dhisgate.verify_export(out, reporter="a", auditor="a")
    except dhisgate.DhisError as exc:
        refusal = str(exc)
    ok = dhisgate.verify_export(out, reporter="a", auditor="b")
    good = refusal is not None and ok["overridden"] is False
    return {"name": "verification-is-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal, "verified": ok,
            "evidence": [
                "self-audit refuses; distinct eyes verify with "
                "overridden False"]}


def _drill_live_server_unverified():
    return {"name": "live-dhis2-server-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against a live DHIS2 aggregate "
                "server is not independently verified here — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = lakehouse.dhis2_export_report()
    good = (rep["engine"] == "dhisgate:" + dhisgate.VERSION
            and rep["replay_identical"] is True
            and "vibes" in rep["unmapped_refusal"])
    return {"name": "adoption-real-lakehouse-dhis2-export-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "lakehouse exports its fixture aggregates "
                "THROUGH dhisgate — adopted from birth"]}


def _drill_census():
    c = dhisgate.census()
    good = (c["org_unit_count"] == 3
            and c["data_element_count"] == 4
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_registries_closed,
    _drill_period_pinned,
    _drill_unmapped_refuses,
    _drill_export_deterministic,
    _drill_verification_four_eyes,
    _drill_live_server_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a ministry report you cannot trace is a spreadsheet",
    "an unmapped indicator is named, never absorbed",
    "a period is pinned data, never prose",
    "the export digest is the contract",
    "verification is four eyes, not two",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": dhisgate.census(),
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
