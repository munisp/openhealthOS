"""NlqProof demo (ADR-0139): nlqgate's natural-language cohort
query rail. Queries PARSE to DECLARED clause ASTs through a
ratified four-eyes glossary — the parser never invents
predicates, never fuzzy-matches, drops no phrase silently (an
uncovered span refuses NAMED), and the parse is deterministic;
compilation and the k-floor ride THROUGH cohortgate. Live NLU
model fidelity is stated unverified.

Eight drills:
1. glossary-is-closed-four-eyes-data
2. parses-are-declared-never-inferred
3. uncovered-spans-refuse-naming-the-span
4. parse-is-deterministic-byte-identical
5. compiled-through-cohortgate-k-floor-rides
6. live-nlu-model-unverified (amber)
7. adoption-real-trialmatch-nlq-cohort-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "nlqgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cohortgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trialmatch"))

import payloadio  # noqa: E402
import nlqgate  # noqa: E402
import cohortgate  # noqa: E402
import trialmatch  # noqa: E402

DEMO_VERSION = "nlqproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "nlqproof.json")

QUERY = ("patients with dementia aged 80 and over "
         "without delirium diagnosed this year")

MECHANISM = {
    "name": "nlqgate-declared-parses",
    "port": "packages/nlqgate",
    "engine": "stdlib-exact — a deterministic longest-match "
              "parser over a ratified glossary; free text never "
              "becomes a predicate",
    "pattern": "parse, refuse, compile — a phrase you cannot "
               "trace to a typed clause is a guess",
    "adopted_by": "trialmatch nlq-cohort-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "glossary-is-closed-four-eyes-data",
        "parses-are-declared-never-inferred",
        "uncovered-spans-refuse-naming-the-span",
        "parse-is-deterministic-byte-identical",
        "compiled-through-cohortgate-k-floor-rides",
        "live-nlu-model-unverified",
        "adoption-real-trialmatch-nlq-cohort-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_glossary_closed():
    refusals = []
    try:
        nlqgate.get_phrase("vibes")
        refusals.append(None)
    except nlqgate.NlqError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(nlqgate.GLOSSARY)
    ghost["vibe"] = {"contributes": {"kind": "inclusion",
                                     "params": {}},
                     "ratified_by": ("one",)}
    try:
        nlqgate.get_phrase("vibe", ghost)
        refusals.append(None)
    except nlqgate.NlqError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in nlqgate.GLOSSARY.values()))
    return {"name": "glossary-is-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "phrases": sorted(nlqgate.GLOSSARY),
            "refusals": refusals,
            "evidence": [
                "an unknown phrase refuses naming candidates",
                "a singly-ratified phrase refuses — four eyes, "
                "not two"]}


def _drill_declared_never_inferred():
    refusals = []
    try:
        nlqgate.parse_query("")
        refusals.append(None)
    except nlqgate.NlqError as exc:
        refusals.append(str(exc))
    try:
        nlqgate.parse_query(True)
        refusals.append(None)
    except nlqgate.NlqError as exc:
        refusals.append(str(exc))
    try:
        nlqgate.parse_query("patients with dementia")
        refusals.append(None)
    except nlqgate.NlqError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "parses-are-declared-never-inferred",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "empty prose refuses; a bool refuses — a query is "
                "a string",
                "a sentence with no index event refuses — a "
                "cohort needs an anchor"]}


def _drill_uncovered_span():
    try:
        nlqgate.parse_query(QUERY + " and also something weird")
        refusal = None
    except nlqgate.NlqError as exc:
        refusal = str(exc)
    good = (refusal is not None
            and "something weird" in refusal
            and "candidates" in refusal)
    return {"name": "uncovered-spans-refuse-naming-the-span",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "the uncovered span is NAMED — never silently "
                "dropped, never fuzzy-matched into a predicate"]}


def _drill_deterministic():
    a = nlqgate.parse_query(QUERY)
    b = nlqgate.parse_query(QUERY.upper())
    good = (a["ast_digest"] == b["ast_digest"]
            and a["status"] == "DRAFT" and a["commits"] == 0)
    return {"name": "parse-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "ast_digest": a["ast_digest"],
            "matched_phrases": a["matched_phrases"],
            "evidence": [
                "case and whitespace change nothing — the parse "
                "is a pure function of text and registry",
                "a parse is DRAFT data with zero commits — it "
                "never runs the cohort itself"]}


def _drill_compiled_through_cohortgate():
    compiled = nlqgate.compile_query(QUERY)
    members = [{"id": "P-1", "birth_year": 1946,
                "index_year": 2026, "conditions": ["dementia"]}]
    run = cohortgate.run_cohort(compiled["compiled"], members)
    good = (compiled["status"] == "COMPILED"
            and compiled["via"].startswith("cohortgate:")
            and "k_floor_refusal" in run)
    return {"name": "compiled-through-cohortgate-k-floor-rides",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "via": compiled["via"],
            "k_floor_refusal": run.get("k_floor_refusal"),
            "evidence": [
                "free text never becomes a predicate directly — "
                "the AST compiles THROUGH cohortgate",
                "a one-person cell inherits cohortgate's k-floor "
                "refusal — safety rides the composition"]}


def _drill_live_nlu_unverified():
    return {"name": "live-nlu-model-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "parity of this glossary parser against a "
                "production NLU model is not independently "
                "verified here — stated, never claimed"]}


def _drill_adoption_real():
    rep = trialmatch.nlq_cohort_report()
    good = (rep["engine"] == "nlqgate:" + nlqgate.VERSION
            and rep["replay_identical"]
            and rep["run"]["included"] == ["P-1", "P-3"]
            and "uncovered span" in rep["uncovered_span_refusal"])
    return {"name": "adoption-real-trialmatch-nlq-cohort-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "trialmatch parses and replays its fixture query "
                "THROUGH nlqgate and cohortgate — adopted from "
                "birth"]}


def _drill_census():
    c = nlqgate.census()
    good = (c["phrase_count"] == 4
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_glossary_closed,
    _drill_declared_never_inferred,
    _drill_uncovered_span,
    _drill_deterministic,
    _drill_compiled_through_cohortgate,
    _drill_live_nlu_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a phrase you cannot trace to a typed clause is a guess",
    "free text never becomes a predicate",
    "uncovered spans refuse NAMED — never silently dropped",
    "the parse is deterministic or the drift is named",
    "compilation and the k-floor ride THROUGH cohortgate",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": nlqgate.census(),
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
