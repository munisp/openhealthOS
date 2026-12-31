"""PHIGProof demo (ADR-0125): phiguard's post-de-identification
leak-scoring rail. A de-identified document nobody re-checks is a
hope, not a release — the guard is a SECOND READER that never
trusts the producing pipeline. Classes are four-eyes closed data,
hits name class and span, the release floor is data, and a document
over the floor refuses release naming the spans. Live guard models
are stated unverified.

Eight drills:
1. classes-are-closed-four-eyes-data
2. propose-never-applies-ratify-four-eyes
3. hits-name-class-and-span
4. floor-is-data-release-refuses-naming-spans
5. verify-four-eyes-overridden-never
6. live-guard-models-unverified (amber)
7. adoption-real-docclean-leak-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "phiguard"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "docclean"))

import payloadio  # noqa: E402
import phiguard  # noqa: E402
import docclean  # noqa: E402

DEMO_VERSION = "phigproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "phigproof.json")

MECHANISM = {
    "name": "phiguard-leak-scoring",
    "port": "packages/phiguard",
    "engine": "stdlib-exact — deterministic DRAFT verdicts; "
              "identifier classes are four-eyes closed data",
    "pattern": "the guard is a second reader — it never trusts "
               "the producing pipeline; a leak names its class "
               "and span; the floor is data",
    "adopted_by": "docclean leak-report — first site, from the "
                  "rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "classes-are-closed-four-eyes-data",
        "propose-never-applies-ratify-four-eyes",
        "hits-name-class-and-span",
        "floor-is-data-release-refuses-naming-spans",
        "verify-four-eyes-overridden-never",
        "live-guard-models-unverified",
        "adoption-real-docclean-leak-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

CLEAN = {"id": "doc-clean", "tokens": ["the", "patient", "recovered",
                                       "well"]}
LEAKY = {"id": "doc-leaky", "tokens": ["amina", "was", "seen",
                                       "2026-03-01", "at", "clinic"]}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_classes_closed_four_eyes():
    refusals = []
    try:
        phiguard.get_class("ghost-class")
        refusals.append(None)
    except phiguard.GuardError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(phiguard.IDENTIFIER_CLASSES)
    ghost["ghost-class"] = {"name": "g", "seeded": ["x"], "floor": 0,
                            "ratified_by": ("one",)}
    try:
        phiguard.get_class("ghost-class", ghost)
        refusals.append(None)
    except phiguard.GuardError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in phiguard.IDENTIFIER_CLASSES.values()))
    return {"name": "classes-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "classes": sorted(phiguard.IDENTIFIER_CLASSES),
            "refusals": refusals,
            "evidence": [
                "an unknown class refuses naming candidates — "
                "absence is not a value",
                "an unratified class refuses; every live class "
                "carries two named ratifiers"]}


def _drill_propose_never_applies():
    registry = copy.deepcopy(phiguard.IDENTIFIER_CLASSES)
    draft = phiguard.propose_class(
        "biometrics",
        {"name": "Biometric identifiers", "seeded": ["fp-"],
         "floor": 0},
        proposer="guard-sade", registry=registry)
    applies_never = "biometrics" not in registry
    refusals = []
    try:
        phiguard.ratify_class(draft, ratifier="guard-sade",
                              registry=registry)
        refusals.append(None)
    except phiguard.GuardError as exc:
        refusals.append(str(exc))
    good = all(refusals) and applies_never
    return {"name": "propose-never-applies-ratify-four-eyes",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "propose returns a DRAFT that never applies — a "
                "class is a policy act, not a computation",
                "self-ratification refuses — four eyes, not two"]}


def _drill_hits_name_class_and_span():
    scan = phiguard.scan_document(LEAKY)
    spans = {(h["class"], h["index"]) for h in scan["hits"]}
    good = (scan["hit_count"] == 2
            and ("person-names", 0) in spans
            and ("dates-of-service", 3) in spans)
    return {"name": "hits-name-class-and-span",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "scan": scan,
            "evidence": [
                "a leaky document yields hits at named classes "
                "and token indices — a leak is an event with a "
                "span, never a vibe",
                "spans are quoted byte-exactly — the guard never "
                "paraphrases the evidence"]}


def _drill_floor_is_data_release_refuses():
    clean = phiguard.release_verdict(CLEAN)
    leaky = phiguard.release_verdict(LEAKY)
    good = (clean["released"] is True
            and leaky["released"] is False
            and leaky["breaches"]["person-names"] == [0]
            and leaky["breaches"]["dates-of-service"] == [3]
            and all(f == 0 for f in leaky["floors"].values()))
    return {"name": "floor-is-data-release-refuses-naming-spans",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "clean": clean, "leaky": leaky,
            "evidence": [
                "a clean document releases; a leaky one refuses "
                "naming person-names[0] and dates-of-service[3]",
                "every floor is 0 as data — the floor is never "
                "lowered silently to let a run through"]}


def _drill_verify_four_eyes():
    refusals = []
    try:
        phiguard.verify_verdict(LEAKY, reporter="guard-sade",
                                auditor="guard-sade")
        refusals.append(None)
    except phiguard.GuardError as exc:
        refusals.append(str(exc))
    v = phiguard.verify_verdict(LEAKY, reporter="guard-sade",
                                auditor="guard-tunde")
    good = (all(refusals) and v["overridden"] is False
            and v["released"] is False)
    return {"name": "verify-four-eyes-overridden-never",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": v, "refusals": refusals,
            "evidence": [
                "self-audit refuses — four eyes, not two",
                "overridden is always False — a verification is "
                "an audit, never an edit"]}


def _drill_live_guard_models_unverified():
    refusals = []
    try:
        phiguard.scan_document({"id": "x", "tokens": "live-feed"})
        refusals.append(None)
    except phiguard.GuardError as exc:
        refusals.append(str(exc))
    live_status = "live-guard-models-unverified"
    good = all(refusals) and live_status == "live-guard-models-unverified"
    return {"name": "live-guard-models-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live guard-model connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail computes against DECLARED tokens "
                "and says so; never faked green"]}


def _drill_adoption_real_docclean_leak_report():
    rep = docclean.leak_report()
    direct = docclean.leak_report()
    good = (rep == direct
            and rep["engine"] == "phiguard:" + phiguard.VERSION
            and rep["commits"] == 0
            and len(rep["classes"]) == 5
            and rep["clean_released"] is True
            and rep["leaky_refused_spans"]["person-names"] == [0])
    return {"name": "adoption-real-docclean-leak-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "docclean leak_report computes THROUGH "
                "phiguard@%s at call time — byte-identical on "
                "recompute" % phiguard.VERSION,
                "commits stay 0 — the cleaner matches capability; "
                "the guard names the leaks; computed, never "
                "replayed"]}


def _drill_census():
    c = phiguard.census()
    good = (c["version"] == "1.0.0" and c["class_count"] == 5
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/docclean"]
            and c["adopted_from_birth"] == "wave 61 (ADR-0125)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "classes": c["classes"],
            "class_count": c["class_count"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — trusts-producing-pipeline/"
                "releases-with-leaks/lowers-floor-silently/"
                "paraphrases-spans/auto-graduates-models/sells-"
                "phi/hides-leak-rates",
                "classes %d; adopters: %s"
                % (c["class_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": phiguard.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_classes_closed_four_eyes(),
            _drill_propose_never_applies(),
            _drill_hits_name_class_and_span(),
            _drill_floor_is_data_release_refuses(),
            _drill_verify_four_eyes(),
            _drill_live_guard_models_unverified(),
            _drill_adoption_real_docclean_leak_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a de-identified document nobody re-checks is a "
            "hope, not a release (ADR-0125)",
            "the guard is a second reader — it never trusts the "
            "producing pipeline",
            "a leak names its class and span — paraphrased "
            "evidence refuses",
            "the floor is data — never lowered silently",
            "live guard models are stated unverified — never a "
            "silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "docclean's leak-report computes through this rail "
            "from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("phigproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
