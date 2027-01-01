"""StateProof demo (ADR-0158): stategate's surface-state
rail. States are closed four-eyes data; every surface
declares coverage — a missing state is NAMED, never a
blank panel. Live device-state coverage is stated
unverified.

Eight drills:
1. states-are-closed-four-eyes-data
2. missing-state-named
3. unknown-surface-refuses
4. covered-surfaces-computed
5. audit-all-names-gaps
6. live-device-state-coverage-unverified (amber)
7. adoption-real-xrelease-surface-states-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "stategate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "xrelease"))

import payloadio  # noqa: E402
import stategate  # noqa: E402
import xrelease  # noqa: E402

DEMO_VERSION = "stateproof-demo@1.0.0"
CLOCK = "2027-01-01T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "stateproof.json")

MECHANISM = {
    "name": "stategate-computed-state-coverage",
    "port": "packages/stategate",
    "engine": "stdlib-exact — closed states; coverage "
              "computed; missing states named",
    "pattern": "declare, cover, name — world-class UX is "
               "defined by its worst states",
    "adopted_by": "xrelease surface-states-report — first "
                  "site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "states-are-closed-four-eyes-data",
        "missing-state-named",
        "unknown-surface-refuses",
        "covered-surfaces-computed",
        "audit-all-names-gaps",
        "live-device-state-coverage-unverified",
        "adoption-real-xrelease-surface-states-report",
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


def _drill_states_closed():
    s = stategate.get_surface("hub")
    refusal = None
    try:
        stategate.get_surface("narnia")
    except stategate.StateError as exc:
        refusal = str(exc)
    good = (sorted(s["states"])
            == ["empty", "error", "loading", "offline"]
            and refusal is not None and "narnia" in refusal)
    return {"name": "states-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "4 states × 3 surfaces, each ratified by two "
                "named eyes — an unknown surface refuses "
                "NAMED"]}


def _drill_missing_state_named():
    res = stategate.audit_surface("traveler")
    good = (res["status"] == "GAPPED"
            and res["missing"] == ["offline"])
    return {"name": "missing-state-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": res,
            "evidence": [
                "a missing state is NAMED — never rendered "
                "as a blank panel"]}


def _drill_unknown_surface_refuses():
    refusal = None
    try:
        stategate.audit_surface("narnia")
    except stategate.StateError as exc:
        refusal = str(exc)
    good = refusal is not None and "narnia" in refusal
    return {"name": "unknown-surface-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "absence is not a value — an unknown surface "
                "refuses NAMED"]}


def _drill_covered_computed():
    hub = stategate.audit_surface("hub")
    tasks = stategate.audit_surface("tasks")
    good = (hub["status"] == "COVERED"
            and tasks["status"] == "COVERED"
            and hub["missing"] == [])
    return {"name": "covered-surfaces-computed",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "result": {"hub": hub, "tasks": tasks},
            "evidence": [
                "coverage is COMPUTED against the closed "
                "state set — never asserted"]}


def _drill_audit_all_names_gaps():
    rep = stategate.audit_all()
    good = (rep["gapped_surfaces"] == ["traveler"]
            and rep["gap_names"] == {"traveler": ["offline"]})
    return {"name": "audit-all-names-gaps",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "the estate audit names every gap by surface "
                "and state"]}


def _drill_live_coverage_unverified():
    return {"name": "live-device-state-coverage-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity of declared states against live "
                "device behavior (low bandwidth, killed "
                "processes) is not independently verified "
                "here — stated, never claimed"]}


def _drill_adoption_real():
    rep = xrelease.surface_states_report()
    good = (rep["engine"] == "stategate:" + stategate.VERSION
            and rep["audit"]["gapped_surfaces"] == ["traveler"]
            and rep["hub"]["status"] == "COVERED")
    return {"name": "adoption-real-xrelease-surface-states-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "xrelease audits surface states THROUGH "
                "stategate — adopted from birth"]}


def _drill_census():
    c = stategate.census()
    good = (c["state_count"] == 4 and c["surface_count"] == 3
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_states_closed,
    _drill_missing_state_named,
    _drill_unknown_surface_refuses,
    _drill_covered_computed,
    _drill_audit_all_names_gaps,
    _drill_live_coverage_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "world-class UX is defined by its worst states",
    "coverage is computed, never asserted",
    "a missing state is named, never a blank panel",
    "states are closed four-eyes data",
    "every surface declares its worst states",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": stategate.census(),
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
