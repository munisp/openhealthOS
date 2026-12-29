"""EquipProof demo (ADR-0123): equipgate's equipment provenance
rail. A device without provenance is a paperweight with a price
tag — models are four-eyes closed data, a serial off the declared
pattern is a counterfeit and refuses naming candidates, service
history is a hash chain (the checksum is the contract), uptime is
DECLARED hours with breaches naming delta_pct. Live telemetry is
stated unverified.

Eight drills:
1. models-are-closed-four-eyes-data
2. propose-never-applies-ratify-four-eyes
3. counterfeit-serial-refuses-naming-candidates
4. history-is-a-hash-chain-tamper-named
5. uptime-breach-escalates-naming-delta
6. live-telemetry-unverified (amber)
7. adoption-real-cmms-provenance-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "equipgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cmms"))

import payloadio  # noqa: E402
import equipgate  # noqa: E402
import cmms  # noqa: E402

DEMO_VERSION = "equipproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "equipproof.json")

MECHANISM = {
    "name": "equipgate-equipment-provenance",
    "port": "packages/equipgate",
    "engine": "stdlib-exact — deterministic DRAFT chains; models "
              "are four-eyes closed data; the checksum is the "
              "contract",
    "pattern": "the rail names WHAT a genuine serial looks like "
               "and chains the service history; tampering refuses "
               "naming the index",
    "adopted_by": "cmms provenance-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "models-are-closed-four-eyes-data",
        "propose-never-applies-ratify-four-eyes",
        "counterfeit-serial-refuses-naming-candidates",
        "history-is-a-hash-chain-tamper-named",
        "uptime-breach-escalates-naming-delta",
        "live-telemetry-unverified",
        "adoption-real-cmms-provenance-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_models_closed_four_eyes():
    refusals = []
    try:
        equipgate.get_model("ghost-model")
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(equipgate.EQUIPMENT)
    ghost["ghost-model"] = {"name": "g", "oem": "x",
                            "serial_prefix": "G-", "serial_length": 5,
                            "uptime_sla_pct": 90.0,
                            "ratified_by": ("one",)}
    try:
        equipgate.get_model("ghost-model", ghost)
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in equipgate.EQUIPMENT.values()))
    return {"name": "models-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "models": sorted(equipgate.EQUIPMENT),
            "refusals": refusals,
            "evidence": [
                "an unknown model refuses naming candidates — "
                "absence is not a value",
                "an unratified entry refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_propose_never_applies():
    registry = copy.deepcopy(equipgate.EQUIPMENT)
    draft = equipgate.propose_model(
        "autoclave-50l",
        {"name": "Autoclave 50L", "oem": "canned-oem-acl",
         "serial_prefix": "ACL-", "serial_length": 10,
         "uptime_sla_pct": 95.0},
        proposer="bio-sade", registry=registry)
    applies_never = "autoclave-50l" not in registry
    refusals = []
    try:
        equipgate.ratify_model(draft, ratifier="bio-sade",
                               registry=registry)
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    good = all(refusals) and applies_never
    return {"name": "propose-never-applies-ratify-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "propose returns a DRAFT that never applies — "
                "a model is a policy act, not a computation",
                "self-ratification refuses — four eyes, not two"]}


def _drill_counterfeit_serial_refuses():
    refusals = []
    try:
        equipgate.check_serial("oxygen-plant-psa-50", "FAKE0-000001")
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    try:
        equipgate.check_serial("oxygen-plant-psa-50", "PSA50-1")
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "counterfeit-serial-refuses-naming-candidates",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a serial off the declared prefix refuses naming "
                "the contract — a counterfeit is an event, never "
                "a shrug",
                "a truncated serial refuses — the pattern is "
                "data, never a regex of convenience"]}


def _drill_history_hash_chain_tamper_named():
    chain = equipgate.seal_history(
        "PSA50-000001",
        [{"day": 1, "actor": "bio-sade", "kind": "commissioned"},
         {"day": 40, "actor": "bio-tunde", "kind": "pm-service"}])
    intact = equipgate.verify_history(chain)
    tampered = copy.deepcopy(chain)
    tampered[1]["kind"] = "edited"
    refusals = []
    try:
        equipgate.verify_history(tampered)
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    good = (intact["intact"] is True and all(refusals)
            and "link 1" in refusals[0])
    return {"name": "history-is-a-hash-chain-tamper-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "chain": chain, "refusals": refusals,
            "evidence": [
                "the sealed chain verifies byte-identical — the "
                "checksum is the contract",
                "a rewritten link refuses naming link 1 — "
                "history is never edited, only appended"]}


def _drill_uptime_breach_escalates_naming_delta():
    plan = equipgate.compute_uptime("oxygen-plant-psa-50",
                                    down_hours=72.0,
                                    window_hours=720.0)
    good = (plan["escalated"] is True and plan["delta_pct"] == 9.0
            and plan["within_sla"] is False)
    return {"name": "uptime-breach-escalates-naming-delta",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": plan,
            "evidence": [
                "72h down in a 720h window is 90.0 pct against a "
                "99.0 SLA — the breach escalates naming "
                "delta_pct 9.0, never averaged away"]}


def _drill_live_telemetry_unverified():
    refusals = []
    try:
        equipgate.compute_uptime("oxygen-plant-psa-50",
                                 down_hours="live-feed",
                                 window_hours=720.0)
        refusals.append(None)
    except equipgate.EquipError as exc:
        refusals.append(str(exc))
    live_status = "live-telemetry-unverified"
    good = all(refusals) and live_status == "live-telemetry-unverified"
    return {"name": "live-telemetry-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live telemetry connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail computes against DECLARED hours and "
                "says so; never faked green"]}


def _drill_adoption_real_cmms_provenance_report():
    rep = cmms.provenance_report()
    direct = cmms.provenance_report()
    good = (rep == direct
            and rep["engine"] == "equipgate:" + equipgate.VERSION
            and rep["commits"] == 0
            and len(rep["models"]) == 3
            and rep["sample_chain"]["intact"] is True)
    return {"name": "adoption-real-cmms-provenance-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "cmms provenance_report computes THROUGH "
                "equipgate@%s at call time — byte-identical on "
                "recompute" % equipgate.VERSION,
                "commits stay 0 — the CMMS matches capability; "
                "the rail names the provenance; computed, never "
                "replayed"]}


def _drill_census():
    c = equipgate.census()
    good = (c["version"] == "1.0.0" and c["model_count"] == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/cmms"]
            and c["adopted_from_birth"] == "wave 59 (ADR-0123)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "models": c["models"],
            "model_count": c["model_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — fabricates-serials/rewrites-"
                "history/accepts-counterfeit/hides-downtime/sells-"
                "fleet-data/verifies-without-four-eyes/averages-"
                "away-uptime",
                "models %d; adopters: %s"
                % (c["model_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": equipgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_models_closed_four_eyes(),
            _drill_propose_never_applies(),
            _drill_counterfeit_serial_refuses(),
            _drill_history_hash_chain_tamper_named(),
            _drill_uptime_breach_escalates_naming_delta(),
            _drill_live_telemetry_unverified(),
            _drill_adoption_real_cmms_provenance_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a device without provenance is a paperweight with a "
            "price tag — models are four-eyes closed data "
            "(ADR-0123)",
            "a serial off the declared pattern is a counterfeit — "
            "refusal names the contract, never guesses",
            "service history is a hash chain — the checksum is "
            "the contract; tampering refuses naming the index",
            "uptime is DECLARED hours — a breach escalates "
            "naming delta_pct, never averaged away",
            "live telemetry is stated unverified — never a "
            "silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "cmms's provenance-report computes through this rail "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("equipproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
