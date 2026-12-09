"""DoseProof demo (ADR-0117): dosegate's dose-calculation verification
rail. A dose you cannot recompute is a prescription rumour: the
formulary is four-eyes closed data, rounding is declared never silent
(down, never up), caps are data flagged capped=True, and the gate
VERIFIES the prescriber's arithmetic naming the delta — it never
prescribes, never overrides, never estimates weight.

Eight drills:
1. formulary-is-closed-four-eyes-data — an unknown drug refuses naming
   candidates; an unratified entry refuses; every entry carries two
   named ratifiers; propose returns a DRAFT that never applies;
   self-ratification refuses — four eyes, not two.
2. weight-is-data-never-a-magic-number — booleans and prose refuse,
   non-positive refuses (absence is not a value), above 500 kg refuses
   with a unit check; the pinned fixture weight computes.
3. rounding-declared-down-never-up — 13.5 kg ceftriaxone computes
   1012.5 mg unrounded and 1000 mg rounded DOWN to the 50 mg step; the
   rule is returned as data; the recompute is byte-identical.
4. cap-is-data-flagged-never-silent — 25 kg amoxicillin computes
   1250 mg unrounded, capped=True at the 1000 mg formulary cap; a
   silently truncated dose is malpractice.
5. gate-verifies-never-overrides — agreement is recorded, disagreement
   ESCALATES naming the delta; overridden is always False; self-audit
   refuses; prose expected dose refuses.
6. adjustment-is-declared-never-inferred (amber) — a renal/hepatic
   adjustment is a DECLARED factor as data, applied explicitly; the
   gate never infers renal function itself. Stated, never faked.
7. adoption-real-medgemma-dose-report — medgemma@2.4.0's dose_report
   computes THROUGH dosegate at call time, byte-identical on recompute.
8. census — the gate reports formulary, rounding rule, posture and
   adopters as computed data; scope is stated.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "dosegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import dosegate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "doseproof-demo@1.0.0"
CLOCK = "2026-12-10T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "doseproof.json"
)

MECHANISM = {
    "name": "dosegate-dose-verification",
    "port": "packages/dosegate",
    "engine": "stdlib-exact — deterministic arithmetic; the formulary "
              "is four-eyes closed data",
    "pattern": "the gate VERIFIES the prescriber's arithmetic naming "
               "the delta; it never prescribes, never overrides, never "
               "estimates weight; rounding and caps are declared data",
    "adopted_by": "medgemma@2.4.0 dose-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "formulary-is-closed-four-eyes-data",
        "weight-is-data-never-a-magic-number",
        "rounding-declared-down-never-up",
        "cap-is-data-flagged-never-silent",
        "gate-verifies-never-overrides",
        "adjustment-is-declared-never-inferred",
        "adoption-real-medgemma-dose-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

FIXTURE_KG = 18
FIXTURE_DRUG = "paracetamol"


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_formulary_closed_four_eyes():
    refusals = []
    try:
        dosegate.get_drug("morphine")
        refusals.append(None)
    except dosegate.DoseError as exc:
        refusals.append(str(exc))
    ghost = {"ghostdrug": {"mg_per_kg": 1.0, "max_mg": 10.0,
                           "round_to": 1.0, "route": "oral",
                           "note": "ghost"}}
    try:
        dosegate.get_drug("ghostdrug", ghost)
        refusals.append(None)
    except dosegate.DoseError as exc:
        refusals.append(str(exc))
    f = dict(dosegate.FORMULARY)
    draft = dosegate.propose_drug(
        "artemether", {"mg_per_kg": 3.0, "max_mg": 120.0,
                       "round_to": 10.0, "route": "im",
                       "note": "severe malaria"},
        proposer="dr-amina", formulary=f)
    applies_never = "artemether" not in f and draft["draft"] is True
    try:
        dosegate.ratify_drug(draft, ratifier="dr-amina", formulary=f)
        refusals.append(None)
    except dosegate.DoseError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and applies_never
            and all(len(e["ratified_by"]) >= 2
                    for e in dosegate.FORMULARY.values())
            and "absence is not a value" in refusals[0]
            and "unratified" in refusals[1]
            and "four eyes" in refusals[2])
    return {
        "name": "formulary-is-closed-four-eyes-data",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "drugs": sorted(dosegate.FORMULARY),
        "refusals": refusals,
        "draft_never_applies": applies_never,
        "evidence": [
            "an unknown drug refuses naming candidates — absence is "
            "not a value",
            "an unratified entry refuses — every live entry carries "
            "two named ratifiers",
            "propose returns a DRAFT that never applies; "
            "self-ratification refuses — four eyes, not two",
        ],
    }


def _drill_weight_is_data():
    refusals = []
    for bad in (True, "heavy", 0, -5, 501):
        try:
            dosegate.calc_dose(bad, FIXTURE_DRUG)
            refusals.append(None)
        except dosegate.DoseError as exc:
            refusals.append(str(exc))
    good = (all(refusals)
            and dosegate.assert_patient_kg(FIXTURE_KG) is True
            and "bool" in refusals[0]
            and "prose" in refusals[1]
            and "absence is not a value" in refusals[2]
            and "check the unit" in refusals[4])
    return {
        "name": "weight-is-data-never-a-magic-number",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusals": refusals,
        "evidence": [
            "a bool is not a weight; prose is not a weight — refused",
            "a non-positive weight is not a patient — absence is not "
            "a value",
            "above 500 kg refuses with a unit check, stated",
            "the pinned fixture weight %d kg computes" % FIXTURE_KG,
        ],
    }


def _drill_rounding_declared_down_never_up():
    a = dosegate.calc_dose(13.5, "ceftriaxone")
    b = dosegate.calc_dose(13.5, "ceftriaxone")
    good = (a == b
            and a["unrounded_mg"] == 1012.5
            and a["dose_mg"] == 1000.0
            and a["round_to"] == 50.0
            and a["rounding_rule"] == "down-never-up")
    return {
        "name": "rounding-declared-down-never-up",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "dose": a,
        "evidence": [
            "13.5 kg x 75 mg/kg = 1012.5 mg unrounded — returned as "
            "data, never discarded silently",
            "rounded DOWN to the 50 mg step: 1000 mg; a round-up "
            "overshoots",
            "the rounding rule is returned as data on every dose",
            "the recompute is byte-identical — a dose that changes "
            "between reads is not arithmetic",
        ],
    }


def _drill_cap_is_data_flagged_never_silent():
    d = dosegate.calc_dose(25, "amoxicillin")
    good = (d["unrounded_mg"] == 1250.0
            and d["capped"] is True
            and d["cap_mg"] == 1000.0
            and d["dose_mg"] == 1000.0)
    return {
        "name": "cap-is-data-flagged-never-silent",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "dose": d,
        "evidence": [
            "25 kg x 50 mg/kg = 1250 mg exceeds the formulary cap",
            "capped=True is flagged; cap_mg is returned as data — a "
            "silently truncated dose is malpractice",
        ],
    }


def _drill_gate_verifies_never_overrides():
    agree = dosegate.verify_dose(FIXTURE_KG, FIXTURE_DRUG, 270.0,
                                 prescriber_id="dr-amina",
                                 auditor_id="pharm-tobi")
    disagree = dosegate.verify_dose(FIXTURE_KG, FIXTURE_DRUG, 300.0,
                                    prescriber_id="dr-amina",
                                    auditor_id="pharm-tobi")
    refusals = []
    try:
        dosegate.verify_dose(FIXTURE_KG, FIXTURE_DRUG, 270.0,
                             prescriber_id="dr-amina",
                             auditor_id="dr-amina")
        refusals.append(None)
    except dosegate.DoseError as exc:
        refusals.append(str(exc))
    try:
        dosegate.verify_dose(FIXTURE_KG, FIXTURE_DRUG, "a lot",
                             prescriber_id="dr-amina",
                             auditor_id="pharm-tobi")
        refusals.append(None)
    except dosegate.DoseError as exc:
        refusals.append(str(exc))
    good = (agree["agrees"] is True and agree["escalated"] is False
            and disagree["agrees"] is False
            and disagree["escalated"] is True
            and disagree["delta_mg"] == 30.0
            and disagree["recomputed_mg"] == 270.0
            and disagree["overridden"] is False
            and agree["overridden"] is False
            and all(refusals))
    return {
        "name": "gate-verifies-never-overrides",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "agree": agree,
        "disagree": disagree,
        "refusals": refusals,
        "evidence": [
            "agreement recorded, not escalated; disagreement escalates "
            "naming delta_mg=30.0 — overridden stays False in both",
            "self-audit refuses: the prescriber never audits their "
            "own order — four eyes, not two",
            "prose is not a dose — refused",
        ],
    }


def _drill_adjustment_declared_never_inferred():
    d = dosegate.calc_dose(FIXTURE_KG, FIXTURE_DRUG,
                           adjustment_factor=0.5)
    refusals = []
    for bad in ("half", 0, 1.5):
        try:
            dosegate.calc_dose(FIXTURE_KG, FIXTURE_DRUG,
                               adjustment_factor=bad)
            refusals.append(None)
        except dosegate.DoseError as exc:
            refusals.append(str(exc))
    good = (d["adjustment_declared"] is True
            and d["unrounded_mg"] == 135.0
            and all(refusals))
    return {
        "name": "adjustment-is-declared-never-inferred",
        "fate": "amber" if good else "red",
        "severity": "amber" if good else "red",
        "dose": d,
        "refusals": refusals,
        "evidence": [
            "a renal/hepatic adjustment is a DECLARED factor as data, "
            "applied explicitly — adjustment_declared=True travels "
            "with the dose",
            "AMBER: the gate never infers renal function itself — "
            "estimating a factor from labs is a clinical decision, "
            "out of scope, stated; never faked green",
            "prose factors refuse; factor 0 refuses; factor >1 is an "
            "escalation, and escalations are clinical, not arithmetic",
        ],
    }


def _drill_adoption_real_medgemma_dose_report():
    report = medgemma.dose_report()
    direct = medgemma.dose_report()
    good = (report == direct
            and medgemma.__version__ == "2.4.0"
            and report["engine"] == "dosegate:" + dosegate.VERSION
            and report["overridden_count"] == 0
            and report["escalated_count"] == 1
            and report["escalated"] == ["dose-0002"]
            and report["capped_cases"] == ["dose-0002"]
            and len(report["audits"]) == 2)
    return {
        "name": "adoption-real-medgemma-dose-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "report": report,
        "engine": report["engine"],
        "evidence": [
            "medgemma@%s dose_report computes THROUGH dosegate@%s at "
            "call time — byte-identical on recompute"
            % (medgemma.__version__, dosegate.VERSION),
            "dose-0002 is capped AND disagrees: the cap is flagged "
            "and the delta escalates; overridden_count stays 0 — "
            "computed, never replayed",
        ],
    }


def _drill_census():
    c = dosegate.census()
    good = (c["version"] == "1.0.0"
            and c["drugs"] == ["amoxicillin", "ceftriaxone",
                               "paracetamol"]
            and c["drug_count"] == 3
            and c["rounding_rule"] == "down-never-up"
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/medgemma"]
            and c["adopter_count"] == 1
            and c["adopted_from_birth"] == "wave 53 (ADR-0117)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "version": c["version"],
        "drugs": c["drugs"],
        "drug_count": c["drug_count"],
        "rounding_rule": c["rounding_rule"],
        "posture": c["posture"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "scope": c["scope"],
        "evidence": [
            "posture 7 × false — prescribes/dispenses/estimates-weight/"
            "rounds-silently/exceeds-max-silently/adjusts-without-"
            "factor/guesses-formulary",
            "formulary %d drugs as four-eyes data; adopters: %s"
            % (c["drug_count"], c["adopters"]),
            "scope: %s" % c["scope"][:96],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": dosegate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_formulary_closed_four_eyes(),
            _drill_weight_is_data(),
            _drill_rounding_declared_down_never_up(),
            _drill_cap_is_data_flagged_never_silent(),
            _drill_gate_verifies_never_overrides(),
            _drill_adjustment_declared_never_inferred(),
            _drill_adoption_real_medgemma_dose_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a dose you cannot recompute is a prescription rumour — "
            "every step is returned as data (ADR-0117)",
            "the formulary is four-eyes closed data — an unratified "
            "entry never computes; self-ratification refuses",
            "rounding is declared, never silent — down, never up; a "
            "round-up overshoots",
            "caps are data — a capped dose is flagged capped=True, "
            "never silently truncated",
            "the gate verifies, never prescribes — disagreement "
            "escalates naming the delta; overridden is always False; "
            "the gate never estimates weight",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@2.4.0's dose-report computes through this gate "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("doseproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
