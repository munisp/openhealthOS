"""OccProof demo (ADR-0121): occgate's occupational-health mandate
rail. A fitness mandate you cannot enumerate is a rumour — mandates
are four-eyes closed data, cohorts are aggregates behind a k-floor
(a small cohort is a re-identification attack), overridden is always
False. Live employer registries are stated unverified.

Eight drills:
1. mandates-are-closed-four-eyes-data
2. propose-never-applies-ratify-four-eyes
3. k-floor-privacy-small-cohort-refuses
4. records-are-declared-never-prose
5. verify-census-four-eyes-overridden-never
6. live-registry-unverified (amber)
7. adoption-real-ohsdk-cohort-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "occgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ohsdk"))

import payloadio  # noqa: E402
import occgate  # noqa: E402
import ohsdk  # noqa: E402

DEMO_VERSION = "occproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "occproof.json")

MECHANISM = {
    "name": "occgate-occupational-mandates",
    "port": "packages/occgate",
    "engine": "stdlib-exact — deterministic DRAFT cohorts; mandates "
              "are four-eyes closed data behind a k-floor",
    "pattern": "the rail names WHO must be tested with WHAT panel; "
               "a cohort is an aggregate; a small cohort refuses",
    "adopted_by": "ohsdk cohort-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "mandates-are-closed-four-eyes-data",
        "propose-never-applies-ratify-four-eyes",
        "k-floor-privacy-small-cohort-refuses",
        "records-are-declared-never-prose",
        "verify-census-four-eyes-overridden-never",
        "live-registry-unverified",
        "adoption-real-ohsdk-cohort-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_mandates_closed_four_eyes():
    refusals = []
    try:
        occgate.get_mandate("ghost-panel")
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(occgate.MANDATED_TESTS)
    ghost["ghost-panel"] = {"name": "g", "tests": ["x"],
                            "renewal_months": 6, "ratified_by": ("one",)}
    try:
        occgate.get_mandate("ghost-panel", ghost)
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in occgate.MANDATED_TESTS.values()))
    return {"name": "mandates-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "mandates": sorted(occgate.MANDATED_TESTS),
            "refusals": refusals,
            "evidence": [
                "an unknown mandate refuses naming candidates — "
                "absence is not a value",
                "an unratified entry refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_propose_never_applies():
    registry = copy.deepcopy(occgate.MANDATED_TESTS)
    draft = occgate.propose_mandate(
        "miners", {"name": "Miners Panel", "tests": ["spirometry"],
                   "renewal_months": 12},
        proposer="occ-sade", registry=registry)
    applies_never = "miners" not in registry
    refusals = []
    try:
        occgate.ratify_mandate(draft, ratifier="occ-sade",
                               registry=registry)
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    good = all(refusals) and applies_never
    return {"name": "propose-never-applies-ratify-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "propose returns a DRAFT that never applies — "
                "a mandate is a policy act, not a computation",
                "self-ratification refuses — four eyes, not two"]}


def _drill_k_floor_privacy():
    refusals = []
    for size in (0, occgate.K_FLOOR - 1):
        cohort = [{"worker": "w%d" % i, "fit": True,
                   "certified_on": 1} for i in range(size)]
        try:
            occgate.cohort_census("food-handlers", cohort)
            refusals.append(None)
        except occgate.OccError as exc:
            refusals.append(str(exc))
    good = all(refusals)
    return {"name": "k-floor-privacy-small-cohort-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "k_floor": occgate.K_FLOOR, "refusals": refusals,
            "evidence": [
                "a cohort below k-floor %d refuses — a small "
                "cohort is a re-identification attack" %
                occgate.K_FLOOR,
                "absence is not a value — the rail never pads a "
                "thin cohort to reach the floor"]}


def _drill_records_declared_never_prose():
    cohort = [{"worker": "w%d" % i, "fit": True, "certified_on": 1}
              for i in range(occgate.K_FLOOR)]
    refusals = []
    bad = [dict(r) for r in cohort]
    bad[0] = {"worker": "w0", "certified_on": 1}
    try:
        occgate.cohort_census("food-handlers", bad)
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    prose = [dict(r) for r in cohort]
    prose[0]["fit"] = "probably"
    try:
        occgate.cohort_census("food-handlers", prose)
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "records-are-declared-never-prose",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a record without declared fitness refuses — "
                "absence is not a value",
                "a prose fitness refuses — fitness is a declared "
                "bool, never a vibe"]}


def _drill_verify_census_four_eyes():
    cohort = [{"worker": "w%d" % i, "fit": i < 5, "certified_on": 1}
              for i in range(6)]
    refusals = []
    try:
        occgate.verify_census("food-handlers", cohort,
                              reporter="occ-sade", auditor="occ-sade")
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    v = occgate.verify_census("food-handlers", cohort,
                              reporter="occ-sade", auditor="occ-tunde")
    good = all(refusals) and v["overridden"] is False
    return {"name": "verify-census-four-eyes-overridden-never",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": v, "refusals": refusals,
            "evidence": [
                "self-audit refuses — four eyes, not two",
                "overridden is always False — a verification is "
                "an audit, never an edit"]}


def _drill_live_registry_unverified():
    refusals = []
    try:
        occgate.cohort_census("food-handlers", True)
        refusals.append(None)
    except occgate.OccError as exc:
        refusals.append(str(exc))
    live_status = "live-registry-unverified"
    good = all(refusals) and live_status == "live-registry-unverified"
    return {"name": "live-registry-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live employer-registry connectivity is "
                "stated unverified until an operator pins it "
                "four-eyes — the rail computes against DECLARED "
                "cohorts and says so; never faked green"]}


def _drill_adoption_real_ohsdk_cohort_report():
    rep = ohsdk.cohort_report()
    direct = ohsdk.cohort_report()
    good = (rep == direct
            and rep["engine"] == "occgate:" + occgate.VERSION
            and rep["commits"] == 0
            and len(rep["mandates"]) == 3
            and rep["sample_census"]["cohort_size"] == 10)
    return {"name": "adoption-real-ohsdk-cohort-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "ohsdk cohort_report computes THROUGH "
                "occgate@%s at call time — byte-identical on "
                "recompute" % occgate.VERSION,
                "commits stay 0 — the SDK matches capability; "
                "the rail names the panels; computed, never "
                "replayed"]}


def _drill_census():
    c = occgate.census()
    good = (c["version"] == "1.0.0" and c["mandate_count"] == 3
            and c["k_floor"] == occgate.K_FLOOR
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/ohsdk"]
            and c["adopted_from_birth"] == "wave 57 (ADR-0121)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "mandates": c["mandates"],
            "mandate_count": c["mandate_count"],
            "k_floor": c["k_floor"], "posture": c["posture"],
            "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — exposes-small-cohorts/"
                "rewrites-certificates/auto-clears-workers/sells-"
                "worker-data/fabricates-mandates/verifies-without-"
                "four-eyes/hides-noncompliance",
                "mandates %d at k-floor %d; adopters: %s"
                % (c["mandate_count"], c["k_floor"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": occgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_mandates_closed_four_eyes(),
            _drill_propose_never_applies(),
            _drill_k_floor_privacy(),
            _drill_records_declared_never_prose(),
            _drill_verify_census_four_eyes(),
            _drill_live_registry_unverified(),
            _drill_adoption_real_ohsdk_cohort_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a fitness mandate you cannot enumerate is a rumour — "
            "mandates are four-eyes closed data (ADR-0121)",
            "a cohort is an aggregate behind a k-floor — a small "
            "cohort is a re-identification attack",
            "fitness is a declared bool — prose refuses; absence "
            "is not a value",
            "overridden is always False — verification is an "
            "audit, never an edit",
            "live employer registries are stated unverified — "
            "never a silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "ohsdk's cohort-report computes through this rail "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("occproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
