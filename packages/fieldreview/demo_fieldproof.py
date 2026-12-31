"""FieldProof demo (ADR-0126): fieldreview's field-level HITL
review rail. A case review that cannot say WHICH field is
unreviewed is a shrug — field sets are four-eyes closed data,
review is EXPLICIT (opening never marks), reviewed is a ratchet
that never resets, comments are hash-chained never deleted, and
the unreviewed count is data. Live case feeds are stated
unverified.

Eight drills:
1. field-sets-are-closed-four-eyes-data
2. review-is-explicit-never-implicit
3. reviewed-is-a-ratchet-never-resets
4. comments-are-hash-chained-tamper-named
5. provenance-never-mixed-unreviewed-count-is-data
6. live-case-feed-unverified (amber)
7. adoption-real-reviewgate-field-review-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "fieldreview"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reviewgate"))

import payloadio  # noqa: E402
import fieldreview  # noqa: E402
import reviewgate  # noqa: E402

DEMO_VERSION = "fieldproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "fieldproof.json")

MECHANISM = {
    "name": "fieldreview-field-hitl",
    "port": "packages/fieldreview",
    "engine": "stdlib-exact — deterministic DRAFT reviews; field "
              "sets are four-eyes closed data; comments hash-"
              "chained",
    "pattern": "the rail names WHICH field is unreviewed; "
               "reviewed is a ratchet; provenance never mixes",
    "adopted_by": "reviewgate field-review-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "field-sets-are-closed-four-eyes-data",
        "review-is-explicit-never-implicit",
        "reviewed-is-a-ratchet-never-resets",
        "comments-are-hash-chained-tamper-named",
        "provenance-never-mixed-unreviewed-count-is-data",
        "live-case-feed-unverified",
        "adoption-real-reviewgate-field-review-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

VALUES = {
    "primary-site": {"value": "C50.4", "source": "ai-suggested"},
    "histologic-type": {"value": "8720", "source": "ai-suggested"},
    "date-of-diagnosis": {"value": "2026-01-15",
                          "source": "human-typed"},
    "laterality": {"value": "left", "source": "human-typed"},
    "treatment-first-course": {"value": "surgery",
                               "source": "human-typed"},
}


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_field_sets_closed_four_eyes():
    refusals = []
    try:
        fieldreview.get_field_set("ghost-set")
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(fieldreview.FIELD_SETS)
    ghost["ghost-set"] = {"name": "g", "fields": ("x",),
                          "ratified_by": ("one",)}
    try:
        fieldreview.get_field_set("ghost-set", ghost)
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in fieldreview.FIELD_SETS.values()))
    return {"name": "field-sets-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "field_sets": sorted(fieldreview.FIELD_SETS),
            "refusals": refusals,
            "evidence": [
                "an unknown field set refuses naming candidates "
                "— absence is not a value",
                "an unratified set refuses; every live set "
                "carries two named ratifiers"]}


def _drill_review_is_explicit():
    case = fieldreview.open_case("naaccr-tumor-core", values=VALUES)
    none_reviewed = all(not f["reviewed"]
                        for f in case["state"].values())
    out = fieldreview.mark_reviewed(case, "primary-site",
                                    by="rev-amina")
    refusals = []
    try:
        fieldreview.mark_reviewed(case, "laterality", by=" ")
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    good = none_reviewed and out["reviewed"] and all(refusals)
    return {"name": "review-is-explicit-never-implicit",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "opening a case marks NOTHING reviewed — review "
                "is an explicit act, never a side effect",
                "a review without a named reviewer is gossip"]}


def _drill_reviewed_is_a_ratchet():
    case = fieldreview.open_case("naaccr-tumor-core", values=VALUES)
    fieldreview.mark_reviewed(case, "primary-site", by="rev-amina")
    out = fieldreview.mark_reviewed(case, "primary-site",
                                    by="rev-tunde")
    good = out["was_already"] and "never resets" in out["note"]
    return {"name": "reviewed-is-a-ratchet-never-resets",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "plan": out,
            "evidence": [
                "a repeat mark is a stated no-op — reviewed "
                "never resets; a failed rerun never moves a "
                "case backwards"]}


def _drill_comments_hash_chained():
    case = fieldreview.open_case("naaccr-tumor-core", values=VALUES)
    fieldreview.add_comment(case, "histologic-type",
                            "confirm ICD-O-3", by="rev-amina")
    fieldreview.add_comment(case, "histologic-type",
                            "confirmed 8720", by="rev-tunde")
    intact = fieldreview.verify_comment_chain(case)
    tampered = copy.deepcopy(case)
    tampered["comment_chain"][1]["text"] = "edited"
    refusals = []
    try:
        fieldreview.verify_comment_chain(tampered)
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    good = (intact["intact"] is True and all(refusals)
            and "link 1" in refusals[0])
    return {"name": "comments-are-hash-chained-tamper-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "chain": case["comment_chain"], "refusals": refusals,
            "evidence": [
                "the comment chain verifies byte-identical — "
                "the checksum is the contract",
                "a rewritten comment refuses naming link 1 — "
                "comments are never deleted or edited"]}


def _drill_provenance_never_mixed():
    refusals = []
    bad = dict(VALUES)
    bad["primary-site"] = {"value": "C50.4", "source": "ai-or-human"}
    try:
        fieldreview.open_case("naaccr-tumor-core", values=bad)
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    case = fieldreview.open_case("naaccr-tumor-core", values=VALUES)
    fieldreview.mark_reviewed(case, "primary-site", by="rev-amina")
    c = fieldreview.review_census(case)
    good = (all(refusals) and c["reviewed"] == 1
            and c["unreviewed"] == 4
            and c["ai_suggested"] == 2)
    return {"name": "provenance-never-mixed-unreviewed-count-is-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "census": c, "refusals": refusals,
            "evidence": [
                "an ai-or-human source refuses — AI and human "
                "provenance are stated, never mixed",
                "the census counts 1 of 5 reviewed naming the "
                "unreviewed fields — the count is data, never "
                "inferred"]}


def _drill_live_case_feed_unverified():
    refusals = []
    try:
        fieldreview.open_case("naaccr-tumor-core",
                              values="live-feed")
        refusals.append(None)
    except fieldreview.FieldReviewError as exc:
        refusals.append(str(exc))
    live_status = "live-case-feed-unverified"
    good = all(refusals) and live_status == "live-case-feed-unverified"
    return {"name": "live-case-feed-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live case-feed connectivity is stated "
                "unverified until an operator pins it four-eyes "
                "— the rail computes against DECLARED values "
                "and says so; never faked green"]}


def _drill_adoption_real_reviewgate_field_review_report():
    rep = reviewgate.field_review_report()
    direct = reviewgate.field_review_report()
    good = (rep == direct
            and rep["engine"] == "fieldreview:" + fieldreview.VERSION
            and rep["commits"] == 0
            and len(rep["field_sets"]) == 3
            and rep["sample_census"]["reviewed"] == 1
            and rep["comment_chain"]["intact"] is True)
    return {"name": "adoption-real-reviewgate-field-review-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "reviewgate field_review_report computes THROUGH "
                "fieldreview@%s at call time — byte-identical on "
                "recompute" % fieldreview.VERSION,
                "commits stay 0 — the gate matches capability; "
                "the rail names the unreviewed; computed, never "
                "replayed"]}


def _drill_census():
    c = fieldreview.census()
    good = (c["version"] == "1.0.0" and c["field_set_count"] == 3
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/reviewgate"]
            and c["adopted_from_birth"] == "wave 62 (ADR-0126)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "field_sets": c["field_sets"],
            "field_set_count": c["field_set_count"],
            "sources": c["sources"], "posture": c["posture"],
            "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — auto-marks-reviewed/resets-"
                "reviewed-status/deletes-comments/mixes-ai-human-"
                "provenance/self-reviews/hides-unreviewed-count/"
                "renumbers-fields",
                "field sets %d; adopters: %s"
                % (c["field_set_count"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": fieldreview.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_field_sets_closed_four_eyes(),
            _drill_review_is_explicit(),
            _drill_reviewed_is_a_ratchet(),
            _drill_comments_hash_chained(),
            _drill_provenance_never_mixed(),
            _drill_live_case_feed_unverified(),
            _drill_adoption_real_reviewgate_field_review_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a case review that cannot say WHICH field is "
            "unreviewed is a shrug (ADR-0126)",
            "review is EXPLICIT — opening a field never marks "
            "it; a review without a named reviewer is gossip",
            "reviewed is a ratchet — it never resets; a failed "
            "rerun never moves a case backwards",
            "comments are hash-chained — never deleted; the "
            "checksum is the contract",
            "live case feeds are stated unverified — never a "
            "silent fallback",
            "a seam unadopted by its own estate is decoration — "
            "reviewgate's field-review-report computes through "
            "this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("fieldproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
