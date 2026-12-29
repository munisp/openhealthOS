"""TatProof demo (ADR-0120): tatgate's diagnostic turnaround rail.
A TAT you cannot account for is a rumour — turnaround contracts are
four-eyes closed data, timestamps are DECLARED (the clock is never
rewritten), a breach escalates naming delta_hours, overridden is
always False. Live analyzer feeds are stated unverified, never a
silent fallback.

Eight drills:
1. contracts-are-closed-four-eyes-data
2. declared-timestamps-clock-never-rewritten
3. missing-order-refuses-absence-not-value
4. breach-escalates-naming-delta-hours
5. verify-aging-four-eyes-overridden-never
6. live-analyzer-unverified (amber)
7. adoption-real-resultloop-tat-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tatgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "resultloop"))

import payloadio  # noqa: E402
import tatgate  # noqa: E402
import resultloop  # noqa: E402

DEMO_VERSION = "tatproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "tatproof.json")

MECHANISM = {
    "name": "tatgate-diagnostic-turnaround",
    "port": "packages/tatgate",
    "engine": "stdlib-exact — deterministic DRAFT aging; contracts "
              "are four-eyes closed data; timestamps are declared",
    "pattern": "the rail names the stage clock; a breach escalates "
               "naming delta_hours; the clock is never rewritten",
    "adopted_by": "resultloop tat-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "contracts-are-closed-four-eyes-data",
        "declared-timestamps-clock-never-rewritten",
        "missing-order-refuses-absence-not-value",
        "breach-escalates-naming-delta-hours",
        "verify-aging-four-eyes-overridden-never",
        "live-analyzer-unverified",
        "adoption-real-resultloop-tat-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

GOOD_STAMPS = {"order": 0.0, "sample": 0.25, "result": 0.5,
               "report": 0.75}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_contracts_closed_four_eyes():
    refusals = []
    try:
        tatgate.get_contract("xyz-ghost")
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(tatgate.TAT_CONTRACTS)
    ghost["xyz-ghost"] = {"name": "g", "tat_hours": 2.0,
                          "ratified_by": ("one",)}
    try:
        tatgate.get_contract("xyz-ghost", ghost)
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    registry = copy.deepcopy(tatgate.TAT_CONTRACTS)
    draft = tatgate.propose_contract(
        "malaria-rdt", {"name": "Malaria RDT", "tat_hours": 0.5},
        proposer="lab-sade", registry=registry)
    applies_never = "malaria-rdt" not in registry
    try:
        tatgate.ratify_contract(draft, ratifier="lab-sade",
                                registry=registry)
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and applies_never
            and all(len(e["ratified_by"]) >= 2
                    for e in tatgate.TAT_CONTRACTS.values()))
    return {"name": "contracts-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "contracts": sorted(tatgate.TAT_CONTRACTS),
            "refusals": refusals,
            "evidence": [
                "an unknown test refuses naming candidates — "
                "absence is not a value",
                "an unratified entry refuses; every live entry "
                "carries two named ratifiers",
                "propose returns a DRAFT that never applies; "
                "self-ratification refuses — four eyes, not two"]}


def _drill_declared_timestamps_clock_never_rewritten():
    refusals = []
    try:
        tatgate.compute_aging("hiv-screen", {"order": 0.0,
                                             "sample": 1.5,
                                             "result": 0.5})
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    try:
        tatgate.compute_aging("hiv-screen", {"order": 0.0,
                                             "sample": "soon"})
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    try:
        tatgate.compute_aging("hiv-screen", True)
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "declared-timestamps-clock-never-rewritten",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a stage travelling backwards in time refuses — "
                "the clock is never rewritten",
                "a prose timestamp refuses — the rail never "
                "estimates time",
                "a bool standing in for timestamps refuses — "
                "timestamps are declared data"]}


def _drill_missing_order_refuses():
    refusals = []
    try:
        tatgate.compute_aging("fbc", {"sample": 1.0,
                                      "result": 2.0})
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "missing-order-refuses-absence-not-value",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "an order without an order timestamp is gossip — "
                "absence is not a value; the rail never assumes "
                "the clock started"]}


def _drill_breach_escalates_naming_delta():
    breached = tatgate.compute_aging(
        "cxr", {"order": 0.0, "sample": 1.0, "result": 10.0,
                "report": 30.0})
    good = (breached["within_tat"] is False
            and breached["escalated"] is True
            and breached["delta_hours"] == 6.0)
    return {"name": "breach-escalates-naming-delta-hours",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": breached,
            "evidence": [
                "a 30h CXR report against a 24h contract "
                "escalates naming delta_hours 6.0 — a breach is "
                "an event with a number, never averaged away"]}


def _drill_verify_aging_four_eyes():
    refusals = []
    try:
        tatgate.verify_aging("hiv-screen", GOOD_STAMPS,
                             reporter="lab-sade", auditor="lab-sade")
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    try:
        tatgate.verify_aging("hiv-screen", GOOD_STAMPS,
                             reporter=" ", auditor="lab-tunde")
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    v = tatgate.verify_aging("hiv-screen", GOOD_STAMPS,
                             reporter="lab-sade", auditor="lab-tunde")
    good = (all(refusals) and v["overridden"] is False
            and v["within_tat"] is True)
    return {"name": "verify-aging-four-eyes-overridden-never",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": v, "refusals": refusals,
            "evidence": [
                "self-audit refuses — four eyes, not two",
                "verification without named parties is gossip",
                "overridden is always False — a verification is "
                "an audit, never an edit"]}


def _drill_live_analyzer_unverified():
    refusals = []
    try:
        tatgate.compute_aging("hiv-screen",
                              {"order": 0.0, "sample": "live-feed"})
        refusals.append(None)
    except tatgate.TATError as exc:
        refusals.append(str(exc))
    live_status = "live-analyzer-unverified"
    good = all(refusals) and live_status == "live-analyzer-unverified"
    return {"name": "live-analyzer-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live analyzer connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail computes against DECLARED timestamps "
                "and says so; never faked green"]}


def _drill_adoption_real_resultloop_tat_report():
    rep = resultloop.tat_report()
    direct = resultloop.tat_report()
    good = (rep == direct
            and rep["engine"] == "tatgate:" + tatgate.VERSION
            and rep["commits"] == 0
            and len(rep["contracts"]) == 3
            and all(p["within_tat"] for p in rep["sample_agings"].values()))
    return {"name": "adoption-real-resultloop-tat-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "resultloop tat_report computes THROUGH "
                "tatgate@%s at call time — byte-identical on "
                "recompute" % tatgate.VERSION,
                "commits stay 0 — the loop matches capability; "
                "the rail names the clock; computed, never "
                "replayed"]}


def _drill_census():
    c = tatgate.census()
    good = (c["version"] == "1.0.0" and c["contract_count"] == 3
            and c["stages"] == ["order", "sample", "result", "report"]
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/resultloop"]
            and c["adopted_from_birth"] == "wave 56 (ADR-0120)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "contracts": c["contracts"],
            "contract_count": c["contract_count"],
            "stages": c["stages"], "posture": c["posture"],
            "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — requeues-silently/rewrites-"
                "clock/edits-timestamps/averages-away-breaches/"
                "auto-releases-criticals/estimates-tat/hides-aging",
                "contracts %d across stages %s; adopters: %s"
                % (c["contract_count"], c["stages"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": tatgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_contracts_closed_four_eyes(),
            _drill_declared_timestamps_clock_never_rewritten(),
            _drill_missing_order_refuses(),
            _drill_breach_escalates_naming_delta(),
            _drill_verify_aging_four_eyes(),
            _drill_live_analyzer_unverified(),
            _drill_adoption_real_resultloop_tat_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a TAT you cannot account for is a rumour — contracts "
            "are four-eyes closed data (ADR-0120)",
            "timestamps are DECLARED — the clock is never "
            "rewritten; the rail never estimates time",
            "absence is not a value — a missing order timestamp "
            "refuses, never assumes the clock started",
            "a breach escalates naming delta_hours — an event "
            "with a number, never averaged away",
            "overridden is always False — verification is an "
            "audit, never an edit",
            "live analyzer feeds are stated unverified — never "
            "a silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "resultloop's tat-report computes through this rail "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("tatproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
