"""ReviewProof demo (ADR-0111): the human-in-the-loop provenance rail.
R4.6: every output shows its work — citations link to passages, scores
show code and inputs, retrieved records are bound by digest. An output
a clinician cannot review is not trusted — it is refused.

Eight drills:
1. kinds-are-closed-data — evidence kinds are a closed vocabulary;
   unknown kind refuses naming candidates.
2. unreviewable-output-refuses — an output without its review list
   refuses; showing no work is the violation the gate names.
3. stripped-provenance-refuses — a missing evidence field refuses
   naming the field; provenance is verbatim data.
4. memory-is-not-evidence — a citation whose source is memory refuses
   as ungrounded, not reviewable.
5. author-never-reviews-own — four-eyes: author and reviewer are
   different named hands; self-review refuses.
6. live-review-unverified (amber) — a live clinician review panel
   needs an operator session, absent in the suite; stated, never
   faked.
7. adoption-real-medgemma-review-report — the estate adoption is
   real: medgemma@2.0.0's review_report() computes the posture
   THROUGH this gate at call time, byte-identical to a direct
   recompute.
8. census — the gate reports kinds, posture, adopters, and adoption
   scope as computed data.
"""

import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "reviewgate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "medgemma"))

import payloadio  # noqa: E402
import reviewgate  # noqa: E402
import medgemma  # noqa: E402

DEMO_VERSION = "reviewproof-demo@1.0.0"
CLOCK = "2026-12-06T00:00:00Z"
OUT = os.path.join(
    os.path.dirname(__file__), "..", "..", "apps", "pwa",
    "reviewproof.json"
)

MECHANISM = {
    "name": "reviewgate-human-in-the-loop-provenance-rail",
    "port": "packages/reviewgate",
    "engine": "stdlib-exact — the posture is checked data; no seed "
              "because there is no randomness",
    "pattern": "R4.6 operationalized: every output shows its work — "
               "unreviewable refuses, stripped provenance refuses, "
               "memory is not evidence, author never reviews own",
    "adopted_by": "medgemma@2.0.0 review-report — first site, from "
                  "the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "kinds-are-closed-data",
        "unreviewable-output-refuses",
        "stripped-provenance-refuses",
        "memory-is-not-evidence",
        "author-never-reviews-own",
        "live-review-unverified",
        "adoption-real-medgemma-review-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EXPECTED_KINDS = 3
EXPECTED_OUTPUTS = 1


def _output(**over):
    d = {"id": "demo-out-1", "text": "Draft findings…",
         "review": [
             {"kind": "citation-span", "claim_id": "claim-1",
              "source_id": "guideline-1", "excerpt_sha256": "abc123"}]}
    d.update(over)
    return d


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_kinds_are_closed_data():
    try:
        reviewgate.assert_reviewable(_output(review=[
            {"kind": "vibes", "claim_id": "c"}]))
        refused, msg = False, ""
    except reviewgate.ReviewRefusal as exc:
        msg = str(exc)
        refused = "citation-span" in msg
    good = (refused
            and len(reviewgate.REVIEWABLE_KINDS) == EXPECTED_KINDS
            and reviewgate.KIND_REQUIRED_FIELDS["computation"]
            == ("code", "inputs"))
    return {
        "name": "kinds-are-closed-data",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "kind_ids": list(reviewgate.REVIEWABLE_KINDS),
        "unknown_refusal": msg,
        "evidence": [
            "the vocabulary is closed: %s"
            % ", ".join(reviewgate.REVIEWABLE_KINDS),
            "unknown kind refuses naming candidates: %s" % msg[:88],
            "required fields per kind are data, never guessed",
        ],
    }


def _drill_unreviewable_output_refuses():
    ok = reviewgate.assert_reviewable(_output())
    try:
        reviewgate.assert_reviewable(_output(review=None))
        refused, msg = False, ""
    except reviewgate.ReviewRefusal as exc:
        msg = str(exc)
        refused = "R4.6" in msg
    good = ok["reviewable"] and refused
    return {
        "name": "unreviewable-output-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "reviewable_passes": ok["reviewable"],
        "refusal": msg,
        "evidence": [
            "an output carrying evidence passes",
            "omitting the review list refuses: %s" % msg[:96],
            "an output that shows no work is not trusted — it is "
            "refused (R4.6)",
        ],
    }


def _drill_stripped_provenance_refuses():
    try:
        reviewgate.assert_reviewable(_output(review=[
            {"kind": "citation-span", "claim_id": "c1",
             "source_id": "s1"}]))
        refused, msg = False, ""
    except reviewgate.ReviewRefusal as exc:
        msg = str(exc)
        refused = "excerpt_sha256" in msg
    good = refused
    return {
        "name": "stripped-provenance-refuses",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusal": msg,
        "evidence": [
            "a citation stripped of its digest refuses: %s"
            % msg[:88],
            "provenance is verbatim data — a stripped field is a "
            "refusal, not a smaller citation",
        ],
    }


def _drill_memory_is_not_evidence():
    try:
        reviewgate.assert_reviewable(_output(review=[
            {"kind": "citation-span", "claim_id": "c1",
             "source_id": "memory", "excerpt_sha256": "abc"}]))
        refused, msg = False, ""
    except reviewgate.ReviewRefusal as exc:
        msg = str(exc)
        refused = "ungrounded" in msg
    good = refused
    return {
        "name": "memory-is-not-evidence",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "refusal": msg,
        "evidence": [
            "a citation from memory refuses: %s" % msg[:88],
            "an answer from memory is ungrounded — labelled, never "
            "reviewable",
        ],
    }


def _drill_author_never_reviews_own():
    ok = reviewgate.record_review("out-1", author="dr-amina",
                                  reviewer="dr-bello")
    try:
        reviewgate.record_review("out-1", author="dr-amina",
                                 reviewer="dr-amina")
        refused, msg = False, ""
    except reviewgate.ReviewRefusal as exc:
        msg = str(exc)
        refused = "four-eyes" in msg
    good = ok["reviewed"] and refused
    return {
        "name": "author-never-reviews-own",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "recorded": ok,
        "self_review_refusal": msg,
        "evidence": [
            "dr-amina authors, dr-bello reviews — recorded",
            "self-review refuses: %s" % msg[:88],
            "the hand that authors never reviews its own output "
            "(R4.6)",
        ],
    }


def _drill_live_review_unverified():
    present = medgemma.weights_present()
    return {
        "name": "live-review-unverified",
        "fate": "amber",
        "severity": "amber",
        "weights_present": present,
        "evidence": [
            "a live clinician review panel is an operator session — "
            "absent in the suite; stated amber, never faked",
            "the rail's posture exists whether or not the panel has "
            "convened — honesty is structural",
            "the fixture review is deterministic and recomputed; the "
            "live panel is stated, not simulated",
        ],
    }


def _drill_adoption_real_medgemma_review_report():
    report = medgemma.review_report()
    # Recompute directly through reviewgate — the report is computed,
    # never replayed.
    direct = reviewgate.review_report(
        [dict(o) for o in medgemma.REVIEW_FIXTURE["outputs"]])
    good = (report == direct
            and report["output_count"] == EXPECTED_OUTPUTS
            and report["unreviewable"] == 0
            and report["kinds_seen"] == list(reviewgate.REVIEWABLE_KINDS))
    return {
        "name": "adoption-real-medgemma-review-report",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "output_count": report["output_count"],
        "unreviewable": report["unreviewable"],
        "kinds_seen": report["kinds_seen"],
        "evidence": [
            "review_report() executed: %d outputs checked, "
            "unreviewable %d"
            % (report["output_count"], report["unreviewable"]),
            "kinds seen: %s" % ", ".join(report["kinds_seen"]),
            "recomputed through reviewgate at demo time and "
            "byte-identical — the posture is computed, never "
            "replayed",
        ],
    }


def _drill_census():
    c = reviewgate.census()
    p = c["posture"]
    good = (len(p) == 6
            and all(v is False for v in p.values())
            and c["reviewable_kinds"] == EXPECTED_KINDS
            and c["adopters"] == ["packages/medgemma"]
            and c["adopted_from_birth"] == "wave 47 (ADR-0111)")
    return {
        "name": "census",
        "fate": "green" if good else "red",
        "severity": "green" if good else "red",
        "adapter": c["adapter"],
        "posture": p,
        "reviewable_kinds": c["reviewable_kinds"],
        "kind_ids": c["kind_ids"],
        "adopters": c["adopters"],
        "adopter_count": c["adopter_count"],
        "adopted_from_birth": c["adopted_from_birth"],
        "adoption_scope": c["adoption_scope"],
        "evidence": [
            "adapter %s — posture 6 × false" % c["adapter"],
            "adopters: %s; scope: %s"
            % (c["adopters"], c["adoption_scope"][:96]),
        ],
    }


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": reviewgate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_kinds_are_closed_data(),
            _drill_unreviewable_output_refuses(),
            _drill_stripped_provenance_refuses(),
            _drill_memory_is_not_evidence(),
            _drill_author_never_reviews_own(),
            _drill_live_review_unverified(),
            _drill_adoption_real_medgemma_review_report(),
            _drill_census(),
        ],
        "doctrine": [
            "every output shows its work — an unreviewable output is "
            "not trusted, it is refused (R4.6)",
            "citations link to passages — a citation stripped of its "
            "digest is a refusal, not a smaller citation",
            "scores show code and inputs — the clinician replays the "
            "arithmetic, never trusts the model's head",
            "retrieved data is bound by digest — the record shown is "
            "the record fetched",
            "memory is not evidence — an answer from memory is "
            "ungrounded, labelled never reviewable",
            "four-eyes — the hand that authors never reviews its own "
            "output",
            "a seam unadopted by its own estate is decoration — "
            "medgemma@2.0.0's review-report computes its posture "
            "through this gate from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("reviewproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["adapter"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
