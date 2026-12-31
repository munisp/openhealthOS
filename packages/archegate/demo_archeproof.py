"""ArcheProof demo (ADR-0143): archegate's openEHR-style
archetyped record rail. A record that fits no ratified
archetype is prose, not clinical data. Validation refuses
NAMING the unknown or missing slot; flattening is
deterministic — byte-identical digest or the drift is named.
Live archetype-catalog fidelity is stated unverified.

Eight drills:
1. archetypes-are-closed-four-eyes-data
2. unknown-slot-refuses-named
3. missing-required-slot-refuses-named
4. flatten-is-deterministic-byte-identical
5. valid-record-validates-named
6. live-archetype-catalog-unverified (amber)
7. adoption-real-lakehouse-archetype-report
8. census
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "archegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lakehouse"))

import payloadio  # noqa: E402
import archegate  # noqa: E402
import lakehouse  # noqa: E402

DEMO_VERSION = "archeproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "archeproof.json")

BP = {"systolic": 120, "diastolic": 80, "position": "sitting"}

MECHANISM = {
    "name": "archegate-archetyped-records",
    "port": "packages/archegate",
    "engine": "stdlib-exact — declared slots with required "
              "flags; canonical flatten, digest is the contract",
    "pattern": "declare, validate, flatten — a record that "
               "fits no archetype is prose",
    "adopted_by": "lakehouse archetype-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "archetypes-are-closed-four-eyes-data",
        "unknown-slot-refuses-named",
        "missing-required-slot-refuses-named",
        "flatten-is-deterministic-byte-identical",
        "valid-record-validates-named",
        "live-archetype-catalog-unverified",
        "adoption-real-lakehouse-archetype-report",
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


def _drill_archetypes_closed():
    a = archegate.get_archetype("observation-bp")
    refusal = None
    try:
        archegate.get_archetype("vibes-note")
    except archegate.ArcheError as exc:
        refusal = str(exc)
    good = (len(a["ratified_by"]) >= 2 and refusal is not None
            and "vibes-note" in refusal)
    return {"name": "archetypes-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "archetypes are closed four-eyes data — an "
                "unknown code refuses NAMING candidates"]}


def _drill_unknown_slot_refuses():
    refusal = None
    try:
        archegate.validate_record("observation-bp",
                                  dict(BP, vibes=1))
    except archegate.ArcheError as exc:
        refusal = str(exc)
    good = refusal is not None and "vibes" in refusal
    return {"name": "unknown-slot-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "an undeclared slot refuses NAMED — prose is "
                "never absorbed"]}


def _drill_missing_slot_refuses():
    refusal = None
    try:
        archegate.validate_record("observation-bp",
                                  {"systolic": 120})
    except archegate.ArcheError as exc:
        refusal = str(exc)
    good = (refusal is not None and "diastolic" in refusal
            and "position" not in refusal)
    return {"name": "missing-required-slot-refuses-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "missing required slots are NAMED — optional "
                "slots stay optional; absence is not a value"]}


def _drill_flatten_deterministic():
    a = archegate.flatten("observation-bp", BP)
    b = archegate.flatten(
        "observation-bp",
        {"position": "sitting", "diastolic": 80,
         "systolic": 120})
    good = a["digest"] == b["digest"]
    return {"name": "flatten-is-deterministic-byte-identical",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "digest": a["digest"],
            "replay_identical": good,
            "evidence": [
                "canonical key order yields a byte-identical "
                "digest across input order — the checksum is "
                "the contract"]}


def _drill_valid_record_validates():
    v = archegate.validate_record("observation-bp", BP)
    good = (v["status"] == "VALID" and v["commits"] == 0
            and v["slots"] == ["diastolic", "position",
                               "systolic"])
    return {"name": "valid-record-validates-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "validation": v,
            "evidence": [
                "a conforming record validates with slots "
                "sorted and named — VALID commits nothing"]}


def _drill_live_catalog_unverified():
    return {"name": "live-archetype-catalog-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "fidelity against the published openEHR CKM "
                "catalog is not independently verified here — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = lakehouse.archetype_report()
    good = (rep["engine"] == "archegate:" + archegate.VERSION
            and rep["replay_identical"] is True
            and "vibes" in rep["unknown_slot_refusal"]
            and "diastolic" in rep["missing_slot_refusal"])
    return {"name": "adoption-real-lakehouse-archetype-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "lakehouse validates and flattens its fixture "
                "observation THROUGH archegate — adopted from "
                "birth"]}


def _drill_census():
    c = archegate.census()
    good = (c["archetype_count"] == 2
            and not any(c["posture"].values()))
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_archetypes_closed,
    _drill_unknown_slot_refuses,
    _drill_missing_slot_refuses,
    _drill_flatten_deterministic,
    _drill_valid_record_validates,
    _drill_live_catalog_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "a record that fits no archetype is prose",
    "unknown slots are named, never absorbed",
    "missing required slots are named — absence is not a value",
    "flattening is deterministic or the drift is named",
    "VALID commits nothing",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": archegate.census(),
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
