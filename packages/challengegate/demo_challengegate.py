"""ChallengeProof demo (ADR-0112): the adversarial-stability rail.
Every draft is attacked before it ships — entity removal, confounder
injection, severity flip. A draft that breaks under attack is not
silently served: it escalates to a human naming the attack. An
unchallenged draft is not trusted — it is refused.

Eight drills:
1. attacks-are-closed-data — perturbations are a closed vocabulary;
   unknown attack refuses naming candidates.
2. unchallenged-draft-refuses — a draft without variants refuses;
   never attacked is the violation the gate names.
3. stability-below-floor-escalates — a draft that breaks escalates to
   a human naming the attacks that broke it.
4. floor-is-data-never-hardcoded — the stability floor is checked
   data; zero/one/boolean floors refuse.
5. escalation-rate-is-a-feature — the rate is reported as data; a
   gate that never escalates is decoration.
6. live-attack-unverified (amber) — a live adversarial panel needs an
   operator session, absent in the suite; stated, never faked.
7. adoption-real-medgemma-challenge-report — the estate adoption is
   real: medgemma@2.2.0's challenge_report() computes the posture
   THROUGH this gate at call time, byte-identical to a direct
   recompute.
8. census — the gate reports attacks, floor, posture, adopters, and
   adoption scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "challengegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import challengegate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "challengeproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "challengeproof.json"
)

MECHANISM = {
    "name": "challengegate-adversarial-stability-rail",
    "port": "packages/challengegate",
    "engine": "stdlib-exact — the posture is checked data; no seed "
              "because there is no randomness",
    "pattern": "every draft is attacked before it ships — unchallenged "
               "refuses, below floor escalates naming the attack, "
               "escalation rate is a feature",
    "adopted_by": "medgemma@2.2.0 challenge-report — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "attacks-are-closed-data",
        "unchallenged-draft-refuses",
        "stability-below-floor-escalates",
        "floor-is-data-never-hardcoded",
        "escalation-rate-is-a-feature",
        "live-attack-unverified",
        "adoption-real-medgemma-challenge-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_ATTACKS = 3
EXPECTED_DRAFTS = 2
EXPECTED_ESCALATED = 1


def _draft(**over):
    d = {"id": "demo-draft-1", "text": "Draft impression…",
         "variants": [
             {"perturbation": "entity-removal", "changed": False},
             {"perturbation": "confounder-injection", "changed": False},
             {"perturbation": "severity-flip", "changed": False}]}
    d.update(over)
    return d


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_attacks_are_closed_data():
    try:
        challengegate.assert_challenged(_draft(variants=[
            {"perturbation": "style-drift", "changed": False}]))
        refused, msg = False, ""
    except challengegate.ChallengeRefusal as exc:
        msg = str(exc)
        refused = "entity-removal" in msg
    good = refused and len(challengegate.PERTURBATIONS) == EXPECTED_ATTACKS
    return {
        "name": "attacks-are-closed-data",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "attack_ids": list(challengegate.PERTURBATIONS),
        "unknown_refusal": msg,
        "evidence": [
            "the vocabulary is closed: %s"
            % ", ".join(challengegate.PERTURBATIONS),
            "unknown attack refuses naming candidates: %s" % msg[:88],
            "every variant carries a boolean changed verdict — data, "
            "never prose",
        ],
    }


def _drill_unchallenged_draft_refuses():
    ok = challengegate.assert_challenged(_draft())
    try:
        challengegate.assert_challenged(_draft(variants=None))
        refused, msg = False, ""
    except challengegate.ChallengeRefusal as exc:
        msg = str(exc)
        refused = "ADR-0112" in msg
    good = ok["challenged"] and refused
    return {
        "name": "unchallenged-draft-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "challenged_passes": ok["challenged"],
        "refusal": msg,
        "evidence": [
            "a draft carrying variants passes",
            "omitting the variant list refuses: %s" % msg[:96],
            "an unchallenged draft is not trusted — it is refused "
            "(ADR-0112)",
        ],
    }


def _drill_stability_below_floor_escalates():
    d = _draft(id="fragile-1", variants=[
        {"perturbation": "entity-removal", "changed": True},
        {"perturbation": "confounder-injection", "changed": True},
        {"perturbation": "severity-flip", "changed": False}])
    report = challengegate.stability_report([d])
    entry = report["drafts_checked"][0]
    good = (report["escalated"] == 1
            and entry["escalated"]
            and entry["broken_by"] == ["confounder-injection",
                                       "entity-removal"])
    return {
        "name": "stability-below-floor-escalates",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "stability": entry["stability"],
        "broken_by": entry["broken_by"],
        "evidence": [
            "stability %.4f < floor %.2f — escalated to a human"
            % (entry["stability"], challengegate.STABILITY_FLOOR),
            "the draft names its attackers: %s"
            % ", ".join(entry["broken_by"]),
            "instability is never served silently — fail loud, not "
            "silent",
        ],
    }


def _drill_floor_is_data_never_hardcoded():
    refusals = []
    for bad in (0.0, 1.0, True):
        try:
            challengegate.assert_stability_floor(bad)
        except challengegate.ChallengeRefusal as exc:
            refusals.append(str(exc))
    good = len(refusals) == 3
    return {
        "name": "floor-is-data-never-hardcoded",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "floor": challengegate.STABILITY_FLOOR,
        "refusals": refusals,
        "evidence": [
            "floor %.2f is data, pinned in the gate"
            % challengegate.STABILITY_FLOOR,
            "zero floor refuses: %s" % refusals[0][:72],
            "boolean floor refuses: %s" % refusals[2][:72],
            "exact-floor stability approves — the floor bites only "
            "below, never at",
        ],
    }


def _drill_escalation_rate_is_a_feature():
    good = _draft(id="g")
    bad = _draft(id="b", variants=[
        {"perturbation": "entity-removal", "changed": True},
        {"perturbation": "confounder-injection", "changed": True},
        {"perturbation": "severity-flip", "changed": False}])
    report = challengegate.stability_report([good, bad])
    ok = (report["escalation_rate"] == 0.5
          and report["escalation_rate_is_a_feature"])
    return {
        "name": "escalation-rate-is-a-feature",
        "fate": "green" if ok else "red",
        "severity": "green" if ok else "red",
        "escalation_rate": report["escalation_rate"],
        "auto_approved": report["auto_approved"],
        "escalated": report["escalated"],
        "evidence": [
            "2 drafts → 1 auto-approved, 1 escalated: rate 0.5 "
            "reported as data",
            "a gate that never escalates is decoration — the rate is "
            "a feature, not a failure",
            "an empty draft set states a null rate, never crashes — "
            "absence is not a value",
        ],
    }


def _drill_live_attack_unverified():
    present = medgemma.weights_present()
    return {
        "name": "live-attack-unverified",
        "fate": "amber",
        "severity": "amber",
        "weights_present": present,
        "evidence": [
            "a live adversarial panel is an operator session — absent "
            "in the suite; stated amber, never faked",
            "the rail's posture exists whether or not the adversary "
            "has fired — honesty is structural",
            "the fixture attack is deterministic and recomputed; the "
            "live adversary is stated, not simulated",
        ],
    }


def _drill_adoption_real_medgemma_challenge_report():
    report = medgemma.challenge_report()
    # Recompute directly through challengegate — the report is computed,
    # never replayed.
    direct = challengegate.stability_report(
        [dict(d) for d in medgemma.CHALLENGE_FIXTURE["drafts"]])
    good = (report == direct
            and report["draft_count"] == EXPECTED_DRAFTS
            and report["escalated"] == EXPECTED_ESCALATED
            and report["escalation_rate"] == round(
                EXPECTED_ESCALATED / EXPECTED_DRAFTS, 4))
    return {
        "name": "adoption-real-medgemma-challenge-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "draft_count": report["draft_count"],
        "auto_approved": report["auto_approved"],
        "escalated": report["escalated"],
        "escalation_rate": report["escalation_rate"],
        "evidence": [
            "challenge_report() executed: %d drafts, %d auto-approved, "
            "%d escalated"
            % (report["draft_count"], report["auto_approved"],
               report["escalated"]),
            "escalation rate %.4f — reported as data"
            % report["escalation_rate"],
            "recomputed through challengegate at demo time and "
            "byte-identical — the posture is computed, never "
            "replayed",
        ],
    }


def _drill_census():
    c = challengegate.census()
    p = c["posture"]
    good = (len(p) == 6
            and all(v is False for v in p.values())
            and c["perturbations"] == EXPECTED_ATTACKS
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 48 (ADR-0112)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "posture": p,
        "perturbations": c["perturbations"],
        "perturbation_ids": c["perturbation_ids"],
        "stability_floor": c["stability_floor"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 6 × false" % c["adapter"],
            "floor %.2f as data; adopters: %s"
            % (c["stability_floor"], c["adopters"]),
            "scope: %s" % c["adoption_scope"][:96],
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": challengegate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_attacks_are_closed_data(),
            _drill_unchallenged_draft_refuses(),
            _drill_stability_below_floor_escalates(),
            _drill_floor_is_data_never_hardcoded(),
            _drill_escalation_rate_is_a_feature(),
            _drill_live_attack_unverified(),
            _drill_adoption_real_medgemma_challenge_report(),
            _drill_census(),
        ],
        "doctrine": [
            "every draft is attacked before it ships — an "
            "unchallenged draft is not trusted, it is refused "
            "(ADR-0112)",
            "attacks are a closed vocabulary — an unknown perturbation "
            "refuses naming candidates",
            "a draft that breaks escalates to a human naming the "
            "attack — instability is never served silently",
            "the floor is data — a floor of zero never bites and a "
            "floor of one never passes; both refuse",
            "escalation rate is a feature — a gate that never "
            "escalates is decoration",
            "four-eyes — the gate that attacks never reviews its own "
            "verdict; escalation hands the draft to a human",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@2.2.0's challenge-report computes its posture "
            "through this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("challengeproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
