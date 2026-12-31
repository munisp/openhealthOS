"""CohortProof demo (ADR-0136): cohortgate's reproducible cohort
rail. Definitions are DECLARED typed data pinned to a concept-set
version; replay returns byte-identical membership; the age-80
boundary is exact; unknown birth dates are counted separately,
never inferred; the k-floor is a stated refusal. Live snapshot
fidelity is stated unverified.

Eight drills:
1. clauses-are-closed-four-eyes-data
2. definitions-are-declared-typed-versioned
3. replay-is-byte-identical
4. age-boundary-is-exact-unknown-is-a-bucket
5. k-floor-is-a-stated-refusal
6. live-cohort-snapshot-unverified (amber)
7. adoption-real-trialmatch-cohort-replay-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "cohortgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "trialmatch"))

import payloadio  # noqa: E402
import cohortgate  # noqa: E402
import trialmatch  # noqa: E402

DEMO_VERSION = "cohortproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "cohortproof.json")

MECHANISM = {
    "name": "cohortgate-reproducible-cohorts",
    "port": "packages/cohortgate",
    "engine": "stdlib-exact — deterministic typed definitions; "
              "replay is byte-identical or the drift is named",
    "pattern": "declare, pin, replay — a cohort you cannot "
               "reproduce is an anecdote",
    "adopted_by": "trialmatch cohort-replay-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "clauses-are-closed-four-eyes-data",
        "definitions-are-declared-typed-versioned",
        "replay-is-byte-identical",
        "age-boundary-is-exact-unknown-is-a-bucket",
        "k-floor-is-a-stated-refusal",
        "live-cohort-snapshot-unverified",
        "adoption-real-trialmatch-cohort-replay-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _definition(**kw):
    base = {"name": "dementia-80plus", "concept_set_version": 3,
            "inclusions": [
                {"kind": "inclusion",
                 "params": {"has_condition": "dementia"}},
                {"kind": "inclusion", "params": {"min_age": 80}}],
            "exclusions": [
                {"kind": "exclusion",
                 "params": {"has_condition": "delirium"}}],
            "index_event": "diagnosis", "window_days": 0}
    base.update(kw)
    return base


def _members():
    return [{"id": "P-3", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-1", "birth_year": 1946, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-2", "birth_year": 1947, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-4", "birth_year": None, "index_year": 2026,
             "conditions": ["dementia"]},
            {"id": "P-5", "birth_year": 1940, "index_year": 2026,
             "conditions": ["dementia", "delirium"]}]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_closed_four_eyes():
    refusals = []
    try:
        cohortgate.get_clause("vibe")
        refusals.append(None)
    except cohortgate.CohortError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(cohortgate.CLAUSES)
    ghost["vibe"] = {"name": "v", "ratified_by": ("one",)}
    try:
        cohortgate.get_clause("vibe", ghost)
        refusals.append(None)
    except cohortgate.CohortError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in cohortgate.CLAUSES.values()))
    return {"name": "clauses-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "clauses": sorted(cohortgate.CLAUSES),
            "refusals": refusals,
            "evidence": [
                "an unknown clause refuses naming candidates",
                "an unratified clause refuses — four eyes, not two"]}


def _drill_declared_typed_versioned():
    refusals = []
    d = _definition()
    del d["index_event"]
    try:
        cohortgate.compile_definition(d)
        refusals.append(None)
    except cohortgate.CohortError as exc:
        refusals.append(str(exc))
    try:
        cohortgate.compile_definition(
            _definition(concept_set_version="v3"))
        refusals.append(None)
    except cohortgate.CohortError as exc:
        refusals.append(str(exc))
    good = all(refusals)
    return {"name": "definitions-are-declared-typed-versioned",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "a definition missing its index event refuses naming "
                "the field — cohort logic is never inferred",
                "a prose concept-set version refuses — a changed "
                "concept set is a NEW VERSION"]}


def _drill_replay_identical():
    a = cohortgate.run_cohort(_definition(), _members())
    b = cohortgate.run_cohort(_definition(),
                              list(reversed(_members())))
    good = (a["membership_digest"] == b["membership_digest"]
            and a["included"] == b["included"])
    return {"name": "replay-is-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "membership_digest": a["membership_digest"],
            "counts": a["counts"],
            "evidence": [
                "reversed input order yields the same digest — "
                "membership order is canonical, never incidental"]}


def _drill_age_boundary():
    run = cohortgate.run_cohort(_definition(), _members())
    good = (run["included"] == ["P-1", "P-3"]
            and run["excluded"] == ["P-2", "P-5"]
            and run["unknown_birth_dates"] == ["P-4"])
    return {"name": "age-boundary-is-exact-unknown-is-a-bucket",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "included": run["included"],
            "excluded": run["excluded"],
            "unknown_birth_dates": run["unknown_birth_dates"],
            "evidence": [
                "the patient aged exactly 80 is in; the 79-year-old "
                "is out; the delirium exclusion overrides",
                "P-4's unknown birth date is its own bucket — "
                "absence is not a value"]}


def _drill_k_floor():
    run = cohortgate.run_cohort(
        _definition(), [m for m in _members() if m["id"] == "P-1"])
    good = "k_floor_refusal" in run
    return {"name": "k-floor-is-a-stated-refusal",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "k_floor_refusal": run.get("k_floor_refusal"),
            "evidence": [
                "a one-person cell is suppressed with the reason "
                "stated — never reported, never silently merged"]}


def _drill_live_snapshot_unverified():
    return {"name": "live-cohort-snapshot-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "live snapshot parity against a production OMOP "
                "instance is not independently verified here — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = trialmatch.cohort_replay_report()
    good = (rep["engine"] == "cohortgate:" + cohortgate.VERSION
            and rep["replay_identical"]
            and rep["run"]["included"] == ["P-1", "P-3"])
    return {"name": "adoption-real-trialmatch-cohort-replay-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "trialmatch replays its fixture cohort THROUGH "
                "cohortgate — adopted from birth"]}


def _drill_census():
    c = cohortgate.census()
    good = (c["clause_count"] == 4 and c["k_floor"] == 5
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_closed_four_eyes,
    _drill_declared_typed_versioned,
    _drill_replay_identical,
    _drill_age_boundary,
    _drill_k_floor,
    _drill_live_snapshot_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a cohort you cannot replay is an anecdote",
    "definitions are typed data pinned to a version",
    "unknown birth dates are a bucket, never a guess",
    "the k-floor is a stated refusal",
    "a changed concept set is a NEW VERSION",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": cohortgate.census(),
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
