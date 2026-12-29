"""HmoProof demo (ADR-0124): hmogate's HMO authorization rail. A
claim without an authorization is a hope, not a receivable — desks
are four-eyes closed data, the rail NEVER auto-approves, an
unlinked claim refuses naming the gap, a denial is an event with a
reason, overridden is always False. Live HMO switching is stated
unverified.

Eight drills:
1. desks-are-closed-four-eyes-data
2. propose-never-applies-ratify-four-eyes
3. never-auto-approves-decision-is-human
4. unlinked-claim-refuses-naming-gap
5. denial-is-an-event-never-hidden
6. live-switch-unverified (amber)
7. adoption-real-nhia-hmo-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hmogate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "nhia"))

import payloadio  # noqa: E402
import hmogate  # noqa: E402
import nhiaclaims  # noqa: E402

DEMO_VERSION = "hmoproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "hmoproof.json")

MECHANISM = {
    "name": "hmogate-hmo-authorization",
    "port": "packages/hmogate",
    "engine": "stdlib-exact — deterministic DRAFT authorizations; "
              "desks are four-eyes closed data; the rail never "
              "auto-approves",
    "pattern": "the rail names WHICH desk owes WHICH decision; "
               "an unlinked claim refuses naming the gap; a "
               "denial is an event with a reason",
    "adopted_by": "nhia hmo-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "desks-are-closed-four-eyes-data",
        "propose-never-applies-ratify-four-eyes",
        "never-auto-approves-decision-is-human",
        "unlinked-claim-refuses-naming-gap",
        "denial-is-an-event-never-hidden",
        "live-switch-unverified",
        "adoption-real-nhia-hmo-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_desks_closed_four_eyes():
    refusals = []
    try:
        hmogate.get_desk("ghost-desk")
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(hmogate.AUTH_DESKS)
    ghost["ghost-desk"] = {"scheme": "G", "tariff_table": "t",
                           "ratified_by": ("one",)}
    try:
        hmogate.get_desk("ghost-desk", ghost)
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in hmogate.AUTH_DESKS.values()))
    return {"name": "desks-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "desks": sorted(hmogate.AUTH_DESKS),
            "refusals": refusals,
            "evidence": [
                "an unknown desk refuses naming candidates — "
                "absence is not a value",
                "an unratified desk refuses; every live desk "
                "carries two named ratifiers"]}


def _drill_propose_never_applies():
    registry = copy.deepcopy(hmogate.AUTH_DESKS)
    draft = hmogate.propose_desk(
        "desk-new-canned",
        {"scheme": "NEW-CANNED", "tariff_table": "canned-v1"},
        proposer="hmo-sade", registry=registry)
    applies_never = "desk-new-canned" not in registry
    refusals = []
    try:
        hmogate.ratify_desk(draft, ratifier="hmo-sade",
                            registry=registry)
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    good = all(refusals) and applies_never
    return {"name": "propose-never-applies-ratify-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "propose returns a DRAFT that never applies — "
                "a desk is a contract act, not a computation",
                "self-ratification refuses — four eyes, not two"]}


def _drill_never_auto_approves():
    plan = hmogate.request_authorization(
        "desk-nhia-ffs-canned", member_id="mem-1",
        tariff_code="CONS-01", est_amount=5000.0)
    refusals = []
    try:
        hmogate.link_claim(plan, {"claim_id": "CLM-1",
                                  "auth_code": plan["auth_code"]})
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    good = (plan["decision"] == "PENDING" and all(refusals)
            and "PENDING" in refusals[0])
    return {"name": "never-auto-approves-decision-is-human",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan, "refusals": refusals,
            "evidence": [
                "a fresh authorization is DRAFT/PENDING — the "
                "rail never auto-approves",
                "a claim against a PENDING authorization refuses "
                "— a decision is a human act with a name"]}


def _drill_unlinked_claim_refuses_naming_gap():
    plan = hmogate.record_decision(
        hmogate.request_authorization(
            "desk-nhia-ffs-canned", member_id="mem-1",
            tariff_code="CONS-01", est_amount=5000.0),
        decision="APPROVED", by="hmo-amina")
    refusals = []
    try:
        hmogate.link_claim(plan, {"claim_id": "CLM-9",
                                  "auth_code": "AUTH-GHOST"})
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    good = all(refusals) and "unlinked" in refusals[0]
    return {"name": "unlinked-claim-refuses-naming-gap",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a claim against a ghost authorization refuses "
                "naming the gap — an unlinked claim is a hope, "
                "not a receivable"]}


def _drill_denial_is_an_event_never_hidden():
    refusals = []
    try:
        hmogate.record_decision(
            hmogate.request_authorization(
                "desk-nhia-ffs-canned", member_id="mem-1",
                tariff_code="CONS-01", est_amount=5000.0),
            decision="DENIED", by="hmo-amina")
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    denied = hmogate.record_decision(
        hmogate.request_authorization(
            "desk-nhia-ffs-canned", member_id="mem-1",
            tariff_code="CONS-01", est_amount=5000.0),
        decision="DENIED", by="hmo-amina", reason="excluded-service")
    try:
        hmogate.link_claim(denied, {"claim_id": "CLM-1",
                                    "auth_code": denied["auth_code"]})
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and "excluded-service" in refusals[1]
            and denied["decision"] == "DENIED")
    return {"name": "denial-is-an-event-never-hidden",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": denied, "refusals": refusals,
            "evidence": [
                "a denial without a reason refuses — a hidden "
                "denial is fraud against the member",
                "a claim against a DENIED authorization refuses "
                "naming the reason — a denial is never "
                "rewritten"]}


def _drill_live_switch_unverified():
    refusals = []
    try:
        hmogate.request_authorization(
            "desk-nhia-ffs-canned", member_id="mem-1",
            tariff_code="CONS-01", est_amount="live-feed")
        refusals.append(None)
    except hmogate.HmoError as exc:
        refusals.append(str(exc))
    live_status = "live-switch-unverified"
    good = all(refusals) and live_status == "live-switch-unverified"
    return {"name": "live-switch-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live HMO-switch connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail computes against DECLARED plans and "
                "says so; never faked green"]}


def _drill_adoption_real_nhia_hmo_report():
    rep = nhiaclaims.hmo_report()
    direct = nhiaclaims.hmo_report()
    good = (rep == direct
            and rep["engine"] == "hmogate:" + hmogate.VERSION
            and rep["commits"] == 0
            and len(rep["desks"]) == 3
            and rep["sample_link"]["linked"] is True)
    return {"name": "adoption-real-nhia-hmo-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "nhia hmo_report computes THROUGH hmogate@%s at "
                "call time — byte-identical on recompute"
                % hmogate.VERSION,
                "commits stay 0 — the claims rail matches "
                "capability; the gate names the desks; "
                "computed, never replayed"]}


def _drill_census():
    c = hmogate.census()
    good = (c["version"] == "1.0.0" and c["desk_count"] == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/nhia"]
            and c["adopted_from_birth"] == "wave 60 (ADR-0124)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "desks": c["desks"],
            "desk_count": c["desk_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — auto-approves/pays-unlinked-"
                "claims/fabricates-tariffs/rewrites-denials/"
                "sells-member-data/verifies-without-four-eyes/"
                "hides-denial-rates",
                "desks %d; adopters: %s"
                % (c["desk_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": hmogate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_desks_closed_four_eyes(),
            _drill_propose_never_applies(),
            _drill_never_auto_approves(),
            _drill_unlinked_claim_refuses_naming_gap(),
            _drill_denial_is_an_event_never_hidden(),
            _drill_live_switch_unverified(),
            _drill_adoption_real_nhia_hmo_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a claim without an authorization is a hope, not a "
            "receivable — desks are four-eyes closed data "
            "(ADR-0124)",
            "the rail NEVER auto-approves — a decision is a "
            "human act with a name",
            "an unlinked claim refuses naming the gap — the "
            "gap is never bridged silently",
            "a denial is an event with a reason — never "
            "hidden, never rewritten",
            "live HMO switching is stated unverified — never "
            "a silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "nhia's hmo-report computes through this rail from "
            "the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("hmoproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
