"""LineageProof demo (ADR-0137): lineagegate's lineage resolution
rail. Every published fact resolves to an immutable locator —
source version, field path, run, rule version, reviewer action —
and one orphan blocks the whole publication, named. Live source
archive resolution is stated unverified.

Eight drills:
1. locator-fields-are-closed-four-eyes-data
2. provenance-is-declared-never-inferred
3. one-orphan-blocks-publication-named
4. verification-counts-resolvable-exactly
5. facts-carry-references-never-embedded-text
6. live-source-archive-unverified (amber)
7. adoption-real-datasetforge-lineage-resolution-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lineagegate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "datasetforge"))

import payloadio  # noqa: E402
import lineagegate  # noqa: E402
import datasetforge  # noqa: E402

DEMO_VERSION = "lineageproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "lineageproof.json")

MECHANISM = {
    "name": "lineagegate-lineage-resolution",
    "port": "packages/lineagegate",
    "engine": "stdlib-exact — deterministic locator resolution; "
              "one orphan blocks publication, named",
    "pattern": "declare the locator, resolve every fact, block "
               "on the first orphan — 100% resolvable is a gate",
    "adopted_by": "datasetforge lineage-resolution-report — "
                  "first site, from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "locator-fields-are-closed-four-eyes-data",
        "provenance-is-declared-never-inferred",
        "one-orphan-blocks-publication-named",
        "verification-counts-resolvable-exactly",
        "facts-carry-references-never-embedded-text",
        "live-source-archive-unverified",
        "adoption-real-datasetforge-lineage-resolution-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}


def _fact(fid="F-1", **kw):
    base = {"id": fid, "value": "pT2",
            "locator": {"source_version": "D3-rev2",
                        "field_path": "page-1/table/stage",
                        "processing_run": "run-2026-12-31-07",
                        "rule_or_model_version": "stage-rules@3",
                        "reviewer_action": "review-441"}}
    base.update(kw)
    return base


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_closed_four_eyes():
    refusals = []
    try:
        lineagegate.get_locator_field("vibes")
        refusals.append(None)
    except lineagegate.LineageError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(lineagegate.LOCATOR_FIELDS)
    ghost["vibes"] = {"name": "v", "ratified_by": ("one",)}
    try:
        lineagegate.get_locator_field("vibes", ghost)
        refusals.append(None)
    except lineagegate.LineageError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in lineagegate.LOCATOR_FIELDS.values()))
    return {"name": "locator-fields-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "locator_fields": sorted(lineagegate.LOCATOR_FIELDS),
            "refusals": refusals,
            "evidence": [
                "an unknown locator field refuses naming candidates",
                "an unratified field refuses — four eyes, not two"]}


def _drill_declared_never_inferred():
    refusal = None
    try:
        lineagegate.declare_fact({"id": "F-2", "value": "x"})
    except lineagegate.LineageError as exc:
        refusal = str(exc)
    good = bool(refusal)
    return {"name": "provenance-is-declared-never-inferred",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "a fact with no locator refuses — provenance is "
                "never inferred after the fact"]}


def _drill_one_orphan_blocks():
    bad = _fact("F-7")
    del bad["locator"]["processing_run"]
    refusal = None
    try:
        lineagegate.publish([_fact("F-1"), bad], by="a", witness="b")
    except lineagegate.LineageError as exc:
        refusal = str(exc)
    good = bool(refusal) and "F-7" in refusal
    return {"name": "one-orphan-blocks-publication-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "F-7's missing run link stops the whole "
                "publication — named, never silently dropped"]}


def _drill_verification_counts():
    bad = _fact("F-7")
    del bad["locator"]["field_path"]
    rep = lineagegate.verify_lineage([_fact("F-1"), _fact("F-2"),
                                      _fact("F-3"), bad],
                                     reporter="a", auditor="b")
    good = rep["orphans"] == ["F-7"] and rep["resolvable_pct"] == 75.0
    return {"name": "verification-counts-resolvable-exactly",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "orphans": rep["orphans"],
            "resolvable_pct": rep["resolvable_pct"],
            "evidence": [
                "three of four resolve: 75.0% — the evaluation "
                "gate of 100% resolvable citations fails honestly"]}


def _drill_no_embedded_text():
    refusal = None
    try:
        lineagegate.declare_fact(
            _fact(source_text="the actual note text"))
    except lineagegate.LineageError as exc:
        refusal = str(exc)
    good = bool(refusal)
    return {"name": "facts-carry-references-never-embedded-text",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusal": refusal,
            "evidence": [
                "source text lives behind its own permission — a "
                "fact is a reference, never a leak"]}


def _drill_live_archive_unverified():
    return {"name": "live-source-archive-unverified",
            "fate": "amber",
            "severity": "amber",
            "evidence": [
                "live immutable-archive resolution is not "
                "independently verified in this environment — "
                "stated, never claimed"]}


def _drill_adoption_real():
    rep = datasetforge.lineage_resolution_report()
    good = (rep["engine"] == "lineagegate:" + lineagegate.VERSION
            and rep["published"] == ["F-1", "F-2", "F-3"]
            and rep["blocked_orphan"] == "F-7")
    return {"name": "adoption-real-datasetforge-lineage-resolution-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "report": rep,
            "evidence": [
                "datasetforge resolves its fixture facts THROUGH "
                "lineagegate — adopted from birth"]}


def _drill_census():
    c = lineagegate.census()
    good = (c["locator_field_count"] == 5
            and not any(c["posture"].values())
            and c["adopters"] == ["packages/datasetforge"])
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c}


DRILLS = [
    _drill_closed_four_eyes,
    _drill_declared_never_inferred,
    _drill_one_orphan_blocks,
    _drill_verification_counts,
    _drill_no_embedded_text,
    _drill_live_archive_unverified,
    _drill_adoption_real,
    _drill_census,
]

DOCTRINE = [
    "every published fact resolves to its source — no exceptions",
    "one orphan blocks publication and is named",
    "provenance is declared, never inferred",
    "a fact is a reference, never embedded text",
    "the locator is immutable",
    "absence is not a value",
]


def run_demo():
    body = {"demo": DEMO_VERSION,
            "generated_at": CLOCK,
            "mechanism": MECHANISM,
            "adapter": lineagegate.census(),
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
