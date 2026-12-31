"""LimitProof demo (ADR-0142): limitgate's disclosure-limit
rail. Minimum necessary is a gate, not a guideline. Each
release purpose carries a ratified four-eyes allowance of
field classes; over-disclosure REFUSES naming the field.
Absence of an allowance is absence of permission. Live
release-manifest fidelity is stated unverified.

Eight drills:
1. allowances-are-closed-four-eyes-data
2. over-disclosure-refuses-named
3. minimum-necessary-is-a-gate
4. require-fails-closed
5. absence-is-not-permission
6. live-release-manifest-unverified (amber)
7. adoption-real-xrelease-disclosure-limit-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "limitgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "xrelease"))

import payloadio  # noqa: E402
import limitgate  # noqa: E402
import xrelease  # noqa: E402

DEMO_VERSION = "limitproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "limitproof.json")

MECHANISM = {
    "name": "limitgate-minimum-necessary",
    "port": "packages/limitgate",
    "engine": "stdlib-exact — allowances are ratified field "
              "classes; over-disclosure refuses named",
    "pattern": "declare, check, refuse — minimum necessary is "
               "a gate, not a guideline",
    "adopted_by": "xrelease disclosure-limit-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "allowances-are-closed-four-eyes-data",
        "over-disclosure-refuses-named",
        "minimum-necessary-is-a-gate",
        "require-fails-closed",
        "absence-is-not-permission",
        "live-release-manifest-unverified",
        "adoption-real-xrelease-disclosure-limit-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

OVER = [{"field": "diagnosis", "field_class": "condition"},
        {"field": "mrn", "field_class": "identifier"}]

CLEAN = [{"field": "diagnosis", "field_class": "condition"},
         {"field": "visit_date", "field_class": "encounter-date"},
         {"field": "vital_status", "field_class": "outcome"}]


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_allowances_closed():
    a = limitgate.get_allowance("treatment-continuity")
    good = (len(a["ratified_by"]) >= 2
            and "condition" in a["allowed"])
    return {"name": "allowances-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "allowance": {"purpose": a["purpose"],
                          "allowed": list(a["allowed"])},
            "evidence": [
                "allowances are ratified four-eyes data — the "
                "registry is closed"]}


def _drill_over_disclosure_refuses():
    res = limitgate.check_manifest(OVER, "registry-submission")
    good = (res["verdict"] == "REFUSED"
            and "mrn" in res["refusal"])
    return {"name": "over-disclosure-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "the mrn is REFUSED by name — over-disclosure "
                "is never quietly dropped"]}


def _drill_minimum_necessary_gate():
    res = limitgate.check_manifest(CLEAN, "registry-submission")
    good = (res["verdict"] == "WITHIN-ALLOWANCE"
            and res["counts"] == {"granted": 3, "refused": 0})
    return {"name": "minimum-necessary-is-a-gate",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a clean manifest passes WITHIN-ALLOWANCE — "
                "the gate distinguishes, it does not blanket-"
                "refuse"]}


def _drill_require_fails_closed():
    refusal = None
    try:
        limitgate.require_within_allowance(
            OVER, "registry-submission")
    except limitgate.LimitError as exc:
        refusal = str(exc)
    good = refusal is not None and "mrn" in refusal
    return {"name": "require-fails-closed",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "the fail-closed variant raises — a release "
                "rail cannot proceed past a named refusal"]}


def _drill_absence_not_permission():
    refusal = None
    try:
        limitgate.check_manifest(CLEAN, "marketing")
    except limitgate.LimitError as exc:
        refusal = str(exc)
    good = (refusal is not None and "marketing" in refusal
            and "absence is not permission" in refusal)
    return {"name": "absence-is-not-permission",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "no allowance exists for marketing — absence "
                "is not permission, never implied"]}


def _drill_live_manifest_unverified():
    return {"name": "live-release-manifest-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against a production release manifest "
                "is not independently verified here — stated, "
                "never claimed"]}


def _drill_adoption_real():
    rep = xrelease.disclosure_limit_report()
    good = (rep["engine"] == "limitgate:" + limitgate.VERSION
            and rep["over_disclosure"]["verdict"] == "REFUSED"
            and rep["within_allowance"]["verdict"]
            == "WITHIN-ALLOWANCE")
    return {"name": "adoption-real-xrelease-disclosure-limit-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "xrelease checks its fixture manifests THROUGH "
                "limitgate — adopted from birth"]}


def _drill_census():
    c = limitgate.census()
    good = (c["purpose_count"] == 4
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_allowances_closed,
    _drill_over_disclosure_refuses,
    _drill_minimum_necessary_gate,
    _drill_require_fails_closed,
    _drill_absence_not_permission,
    _drill_live_manifest_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "minimum necessary is a gate, not a guideline",
    "over-disclosure refuses named — never quietly dropped",
    "absence is not permission",
    "allowances are ratified four-eyes data",
    "a clean manifest passes — the gate distinguishes",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": limitgate.census(),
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
