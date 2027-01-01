"""OmopProof demo (ADR-0144): omopgate's OMOP CDM projection
rail. Domains are closed four-eyes data; the vocabulary
version is pinned — a changed vocabulary is a NEW VERSION,
named. Unmapped source codes REFUSE NAMED; the projection is
deterministic — byte-identical digest across input order.
Live vocabulary-diff fidelity is stated unverified.

Eight drills:
1. domains-are-closed-four-eyes-data
2. unmapped-source-code-refuses-named
3. vocabulary-version-is-pinned
4. projection-is-deterministic-byte-identical
5. rows-sort-canonically
6. live-vocabulary-diff-unverified (amber)
7. adoption-real-datasetforge-omop-projection-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "omopgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "datasetforge"))

import payloadio  # noqa: E402
import omopgate  # noqa: E402
import datasetforge  # noqa: E402

DEMO_VERSION = "omopproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "omopproof.json")

RECORDS = [
    {"domain": "condition", "source_code": "E11",
     "person_ref": "P-2", "date": "2026-01-01"},
    {"domain": "condition", "source_code": "I10",
     "person_ref": "P-1", "date": "2026-01-01"},
    {"domain": "drug", "source_code": "MET500",
     "person_ref": "P-2", "date": "2026-01-02"},
]
MAPPINGS = {"E11": 201826, "I10": 320128, "MET500": 1503297}

MECHANISM = {
    "name": "omopgate-pinned-projection",
    "port": "packages/omopgate",
    "engine": "stdlib-exact — closed domains, pinned "
              "vocabulary, canonical row order",
    "pattern": "declare, map, project — an unmapped code is "
               "named, never absorbed",
    "adopted_by": "datasetforge omop-projection-report — "
                  "first site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "domains-are-closed-four-eyes-data",
        "unmapped-source-code-refuses-named",
        "vocabulary-version-is-pinned",
        "projection-is-deterministic-byte-identical",
        "rows-sort-canonically",
        "live-vocabulary-diff-unverified",
        "adoption-real-datasetforge-omop-projection-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _stamp(body):
    packed = json.dumps(body, sort_keys=True,
                        separators=(",", ":")).encode()
    body["sha256"] = hashlib.sha256(packed).hexdigest()
    return body


def _drill_domains_closed():
    d = omopgate.get_domain("condition")
    refusal = None
    try:
        omopgate.get_domain("vibes")
    except omopgate.OmopError as exc:
        refusal = str(exc)
    good = (d["table"] == "condition_occurrence"
            and len(d["ratified_by"]) >= 2
            and refusal is not None and "vibes" in refusal)
    return {"name": "domains-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "domains are closed four-eyes data — an "
                "unknown domain refuses NAMING candidates"]}


def _drill_unmapped_refuses():
    refusal = None
    try:
        omopgate.project(RECORDS, {"E11": 201826})
    except omopgate.OmopError as exc:
        refusal = str(exc)
    good = (refusal is not None and "I10" in refusal
            and "MET500" in refusal)
    return {"name": "unmapped-source-code-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "every unmapped source code is NAMED — a "
                "projection never absorbs what it cannot map"]}


def _drill_vocabulary_pinned():
    refusal = None
    try:
        omopgate.project(RECORDS, MAPPINGS,
                         vocabulary_version="latest")
    except omopgate.OmopError as exc:
        refusal = str(exc)
    good = (refusal is not None
            and omopgate.VOCABULARY_VERSION == 20261231
            and "NEW VERSION" in refusal)
    return {"name": "vocabulary-version-is-pinned",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "vocabulary_version": omopgate.VOCABULARY_VERSION,
            "evidence": [
                "the vocabulary version is a pinned positive "
                "int — prose like 'latest' refuses; a changed "
                "vocabulary is a NEW VERSION, named"]}


def _drill_projection_deterministic():
    a = omopgate.project(RECORDS, MAPPINGS)
    b = omopgate.project(list(reversed(RECORDS)), MAPPINGS)
    good = a["projection_digest"] == b["projection_digest"]
    return {"name": "projection-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "projection_digest": a["projection_digest"],
            "replay_identical": good,
            "evidence": [
                "reversed input yields a byte-identical "
                "projection digest — the checksum is the "
                "contract"]}


def _drill_rows_sorted():
    p = omopgate.project(RECORDS, MAPPINGS)
    keys = [(r["table"], r["person_ref"], r["source_code"])
            for r in p["rows"]]
    good = keys == sorted(keys)
    return {"name": "rows-sort-canonically",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "rows": p["rows"],
            "evidence": [
                "rows sort by (table, person_ref, source_code) "
                "— order is data, never insertion luck"]}


def _drill_live_vocab_unverified():
    return {"name": "live-vocabulary-diff-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against a live Athena/OMOP vocabulary "
                "release is not independently verified here — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = datasetforge.omop_projection_report()
    good = (rep["engine"] == "omopgate:" + omopgate.VERSION
            and rep["replay_identical"] is True
            and "I10" in rep["unmapped_refusal"]
            and rep["hierarchy"]["status"] == "ROLLED-UP"
            and "999999" in rep["unknown_concept_refusal"])
    return {"name": "adoption-real-datasetforge-omop-projection-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "datasetforge projects its fixture records "
                "THROUGH omopgate — adopted from birth"]}


def _drill_census():
    c = omopgate.census()
    good = (c["domain_count"] == 6
            and c["vocabulary_version"] == 20261231
            and c["hierarchy_concept_count"] == 6
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_domains_closed,
    _drill_unmapped_refuses,
    _drill_vocabulary_pinned,
    _drill_projection_deterministic,
    _drill_rows_sorted,
    _drill_live_vocab_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "an unmapped code is named, never absorbed",
    "a changed vocabulary is a NEW VERSION, named",
    "the projection digest is the contract",
    "row order is data, never insertion luck",
    "domains are closed four-eyes data",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": omopgate.census(),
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
