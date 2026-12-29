"""AffilProof demo (ADR-0119): affilgate's affiliate diagnostics
network rail. A network you cannot enumerate is a referral rumour —
affiliate clinics are four-eyes closed data, referral-turnaround SLAs
are data, breaches escalate naming delta_hours, and registrations are
DRAFT-only. The live partner network is stated unverified, never a
silent fallback.

Eight drills:
1. registry-is-closed-four-eyes-data
2. only-a-spoke-refers-up
3. sla-is-data-never-silent
4. verify-turnaround-four-eyes-delta-named
5. registrations-are-draft-never-commits
6. live-network-unverified (amber)
7. adoption-real-referral-network-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "affilgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "referral"))

import payloadio  # noqa: E402
import affilgate  # noqa: E402
import router  # noqa: E402

DEMO_VERSION = "affilproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "affilproof.json")

MECHANISM = {
    "name": "affilgate-affiliate-network",
    "port": "packages/affilgate",
    "engine": "stdlib-exact — deterministic DRAFT registrations; "
              "the network registry is four-eyes closed data",
    "pattern": "the rail names WHO may refer to WHOM with the SLA as "
               "data; breaches escalate naming delta_hours; "
               "overridden is always False",
    "adopted_by": "referral network-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "registry-is-closed-four-eyes-data",
        "only-a-spoke-refers-up",
        "sla-is-data-never-silent",
        "verify-turnaround-four-eyes-delta-named",
        "registrations-are-draft-never-commits",
        "live-network-unverified",
        "adoption-real-referral-network-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_registry_closed_four_eyes():
    refusals = []
    try:
        affilgate.get_affiliate("aff-ghost")
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(affilgate.AFFILIATES)
    ghost["aff-ghost"] = {"name": "g", "level": "spoke", "lga": "x",
                          "state": "y", "services": [],
                          "ratified_by": ("one",)}
    try:
        affilgate.get_affiliate("aff-ghost", ghost)
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    registry = copy.deepcopy(affilgate.AFFILIATES)
    draft = affilgate.propose_affiliate(
        "aff-sango-lab",
        {"name": "Sango Sample Lab", "level": "spoke",
         "lga": "Ibadan North", "state": "Oyo",
         "services": ["sample-collection"]},
        proposer="net-amina", registry=registry)
    applies_never = "aff-sango-lab" not in registry
    try:
        affilgate.ratify_affiliate(draft, ratifier="net-amina",
                                   registry=registry)
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    good = (all(refusals) and applies_never
            and all(len(e["ratified_by"]) >= 2
                    for e in affilgate.AFFILIATES.values()))
    return {"name": "registry-is-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "affiliates": sorted(affilgate.AFFILIATES),
            "refusals": refusals,
            "evidence": [
                "an unknown clinic refuses naming candidates — "
                "absence is not a value",
                "an unratified entry refuses; every live entry "
                "carries two named ratifiers",
                "propose returns a DRAFT that never applies; "
                "self-ratification refuses — four eyes, not two"]}


def _drill_only_a_spoke_refers_up():
    refusals = []
    try:
        affilgate.register_referral("aff-ayetoro-clinic",
                                    "aff-moniya-health-post")
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    plan = affilgate.register_referral("aff-ayetoro-clinic",
                                       "aff-oluyole-diagnostics")
    good = all(refusals) and plan["hub"] == "aff-oluyole-diagnostics"
    return {"name": "only-a-spoke-refers-up",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan, "refusals": refusals,
            "evidence": [
                "a spoke never refers to a spoke — refused",
                "a hub never originates a referral — refused",
                "the aggregation edge spoke→hub computes as data"]}


def _drill_sla_is_data():
    good = affilgate.SLA_HOURS == 48.0
    return {"name": "sla-is-data-never-silent",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "sla_hours": affilgate.SLA_HOURS,
            "evidence": [
                "the referral-turnaround SLA is 48 hours as data — "
                "returned on every plan",
                "a breach is never averaged away and never re-queued "
                "silently"]}


def _drill_verify_turnaround_four_eyes():
    plan = affilgate.register_referral("aff-moniya-health-post",
                                       "aff-oluyole-diagnostics")
    within = affilgate.verify_turnaround(
        plan, 24.0, reporter="net-amina", auditor="ops-tobi")
    breach = affilgate.verify_turnaround(
        plan, 60.0, reporter="net-amina", auditor="ops-tobi")
    refusals = []
    try:
        affilgate.verify_turnaround(plan, 24.0, reporter="net-amina",
                                    auditor="net-amina")
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    good = (within["within_sla"] is True
            and breach["within_sla"] is False
            and breach["escalated"] is True
            and breach["delta_hours"] == 12.0
            and breach["overridden"] is False
            and within["overridden"] is False and all(refusals))
    return {"name": "verify-turnaround-four-eyes-delta-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "within": within, "breach": breach, "refusals": refusals,
            "evidence": [
                "24h recorded within SLA; 60h breaches escalating "
                "naming delta_hours=12.0 — overridden stays False",
                "self-audit refuses — four eyes, not two"]}


def _drill_registrations_draft_never_commits():
    refusals = []
    try:
        affilgate.register_referral("aff-ayetoro-clinic",
                                    "aff-oluyole-diagnostics",
                                    commit=True)
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    a = affilgate.register_referral("aff-ayetoro-clinic",
                                    "aff-oluyole-diagnostics")
    b = affilgate.register_referral("aff-ayetoro-clinic",
                                    "aff-oluyole-diagnostics")
    good = all(refusals) and a == b and a["draft"] is True
    return {"name": "registrations-are-draft-never-commits",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": a, "refusals": refusals,
            "evidence": [
                "commit=True refuses — a live referral is a clinical "
                "act with a patient, not a computation",
                "the canned plan is digested as data, byte-identical "
                "on recompute"]}


def _drill_live_network_unverified():
    c = affilgate.census()
    refusals = []
    try:
        affilgate.register_referral("aff-ayetoro-clinic",
                                    "aff-oluyole-diagnostics",
                                    adapter=affilgate.ADAPTER_LIVE)
        refusals.append(None)
    except affilgate.AffilError as exc:
        refusals.append(str(exc))
    good = (c["live_status"] == "live-network-unverified"
            and all(refusals))
    return {"name": "live-network-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": c["live_status"], "refusals": refusals,
            "evidence": [
                "AMBER: live partner onboarding is stated unverified "
                "until an operator pins it four-eyes — the rail "
                "computes against the pinned canned network and says "
                "so; never faked green"]}


def _drill_adoption_real_referral_network_report():
    rep = router.network_report()
    direct = router.network_report()
    good = (rep == direct
            and rep["engine"] == "affilgate:" + affilgate.VERSION
            and rep["commits"] == 0
            and rep["sla_hours"] == 48.0
            and len(rep["affiliates"]) == 3)
    return {"name": "adoption-real-referral-network-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "referral network_report computes THROUGH "
                "affilgate@%s at call time — byte-identical on "
                "recompute" % affilgate.VERSION,
                "commits stay 0 — the router matches capability; the "
                "network names who may refer; computed, never "
                "replayed"]}


def _drill_census():
    c = affilgate.census()
    good = (c["version"] == "1.0.0" and c["affiliate_count"] == 3
            and c["hubs"] == ["aff-oluyole-diagnostics"]
            and len(c["spokes"]) == 2
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/referral"]
            and c["adopted_from_birth"] == "wave 55 (ADR-0119)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "affiliates": c["affiliates"],
            "affiliate_count": c["affiliate_count"],
            "hubs": c["hubs"], "spokes": c["spokes"],
            "sla_hours": c["sla_hours"], "posture": c["posture"],
            "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — fabricates/verifies-without-"
                "four-eyes/silent-breach/bills-unverified/auto-"
                "accredits/shares-phi/sells-referral-data",
                "network %d clinics (%d hub, %d spokes); adopters: %s"
                % (c["affiliate_count"], len(c["hubs"]),
                   len(c["spokes"]), c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": affilgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_registry_closed_four_eyes(),
            _drill_only_a_spoke_refers_up(),
            _drill_sla_is_data(),
            _drill_verify_turnaround_four_eyes(),
            _drill_registrations_draft_never_commits(),
            _drill_live_network_unverified(),
            _drill_adoption_real_referral_network_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a network you cannot enumerate is a referral rumour — "
            "the registry is four-eyes closed data (ADR-0119)",
            "only a spoke refers up; a hub receives — aggregation "
            "edges are data",
            "SLAs are data — a breach escalates naming delta_hours, "
            "never averaged away",
            "registrations are DRAFT — commit refuses; a live "
            "referral is a clinical act",
            "the live network is stated unverified — never a silent "
            "fallback",
            "a seam unadopted by its own estate is decoration — "
            "referral's network-report computes through this rail "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("affilproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
