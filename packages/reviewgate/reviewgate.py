"""ReviewGate — the human-in-the-loop provenance rail (ADR-0111).

R4.6: trust it like a really smart intern who ALWAYS SHOWS THEIR
WORK. Every output must be reviewable by a clinician: citations link
to the exact source passage, computed scores show the code and the
inputs used, and retrieved data shown is the actual record fetched.
An output a clinician cannot review is not trusted — it is refused.

Doctrines honoured:
- ADR-0005: stdlib-only; no provenance SDK, no audit library.
- Fail-closed: unreviewable output, stripped provenance, memory cited
  as evidence, score without code, reviewer-is-author — each refuses
  NAMING its reason.
- Absence is not a value: empty output, empty review list, missing
  inputs — stated refusals, never defaults.
- Evidence kinds are DATA: a closed vocabulary; unknown kind refuses
  naming candidates.
- Four-eyes: the hand that authors never reviews its own output.
- The gate never fetches live sources: review posture is computed
  from the evidence bound to the output at call time.
"""

VERSION = "1.0.0"
ADAPTER = "stdlib-exact"

ADOPTERS = ("packages/medgemma",)
ADOPTED_FROM_BIRTH = "wave 47 (ADR-0111)"
ADOPTION_SCOPE = (
    "medgemma's review-report is the estate's only generative-output "
    "review posture computed through this gate — every draft carries "
    "reviewable evidence BEFORE it ships (ADR-0111); every other "
    "surface emits no generative drafts — census scope stated"
)

# The reviewable evidence kinds as a closed vocabulary (R4.6). An
# output's review list may contain ONLY these kinds; unknown kind
# refuses naming candidates.
REVIEWABLE_KINDS = (
    "citation-span",     # a passage bound to a source by digest
    "computation",       # code text + inputs bound to the result
    "retrieval-binding", # the actual record retrieved, bound by digest
)

# Evidence items must carry these fields per kind — data, never
# guessed.
KIND_REQUIRED_FIELDS = {
    "citation-span": ("claim_id", "source_id", "excerpt_sha256"),
    "computation": ("code", "inputs"),
    "retrieval-binding": ("record_id", "record_sha256"),
}


class ReviewGateError(Exception):
    """Generic gate failure."""


class ReviewRefusal(ReviewGateError):
    """Stated refusal — always names its reason."""


# ---------------------------------------------------------------------------
# The review gate: an output without reviewable evidence refuses.
# ---------------------------------------------------------------------------

def assert_reviewable(output):
    """An output must carry a non-empty review list of evidence items
    from the closed vocabulary. Unreviewable refuses citing R4.6;
    unknown kind refuses naming candidates."""
    if not isinstance(output, dict):
        raise ReviewRefusal(
            "output %r — refused: outputs are data, not prose" % output
        )
    text = output.get("text")
    if not text or not text.strip():
        raise ReviewRefusal(
            "empty output — refused: absence is not a value; an empty "
            "output shows no work"
        )
    review = output.get("review")
    if review is None or not review:
        raise ReviewRefusal(
            "unreviewable output — refused: every output must be "
            "reviewable by a clinician; an output that shows no work "
            "is not trusted, it is refused (R4.6)"
        )
    if not isinstance(review, list):
        raise ReviewRefusal(
            "review %r — refused: the review list is data" % review
        )
    for i, item in enumerate(review):
        if not isinstance(item, dict):
            raise ReviewRefusal(
                "review item %d %r — refused: evidence is data"
                % (i, item)
            )
        kind = item.get("kind")
        if kind not in REVIEWABLE_KINDS:
            raise ReviewRefusal(
                "unknown review kind %r — refused: closed vocabulary; "
                "candidates: %s" % (kind, list(REVIEWABLE_KINDS))
            )
        for field in KIND_REQUIRED_FIELDS[kind]:
            if field not in item or item[field] in (None, ""):
                raise ReviewRefusal(
                    "review item %d (%s) missing %s — refused: "
                    "absence is not a value" % (i, kind, field)
                )
        if kind == "citation-span" and item.get("source_id") == "memory":
            raise ReviewRefusal(
                "memory cited as source — refused: an answer from "
                "memory is ungrounded, not reviewable (R4.6)"
            )
    return {"reviewable": True, "kinds": sorted(
        set(item["kind"] for item in review))}


def assert_computation_provenance(item):
    """A computation evidence item shows the code AND the inputs —
    the clinician replays the arithmetic, never trusts it."""
    if not isinstance(item, dict) or item.get("kind") != "computation":
        raise ReviewRefusal(
            "item %r — refused: expected computation evidence" % item
        )
    code = item.get("code")
    inputs = item.get("inputs")
    if not code or not code.strip():
        raise ReviewRefusal(
            "score without code — refused: the displayed number must "
            "come from executed code, never from the model's head "
            "(R4.6)"
        )
    if inputs is None or inputs == {} or inputs == []:
        raise ReviewRefusal(
            "score without inputs — refused: a computed score shows "
            "the inputs used; absence is not a value (R4.6)"
        )
    return {"code": code, "inputs": inputs, "replayable": True}


# ---------------------------------------------------------------------------
# Four-eyes: the review is recorded by a hand that is not the author.
# ---------------------------------------------------------------------------

def record_review(output_id, *, author, reviewer):
    """Record the human review. Author and reviewer are named hands;
    the author never reviews their own output."""
    if not output_id:
        raise ReviewRefusal(
            "unnamed output — refused: reviews name their output"
        )
    if not author or not reviewer:
        raise ReviewRefusal(
            "unnamed hands — refused: a review names author and "
            "reviewer"
        )
    if author == reviewer:
        raise ReviewRefusal(
            "author-reviewed own output — refused: four-eyes; the "
            "hand that authors never reviews its own output (R4.6)"
        )
    return {"output_id": output_id, "author": author,
            "reviewer": reviewer, "reviewed": True}


# ---------------------------------------------------------------------------
# Review report: the posture, computed for an output set.
# ---------------------------------------------------------------------------

def review_report(outputs):
    checked = []
    for output in outputs:
        assert_reviewable(output)
        checked.append({"id": output.get("id", "unnamed"),
                        "reviewable": True,
                        "kinds": sorted(set(
                            item["kind"] for item in output["review"]))})
    return {
        "outputs_checked": checked,
        "output_count": len(checked),
        "unreviewable": 0,
        "kinds_seen": sorted(set(
            k for c in checked for k in c["kinds"])),
        "note": (
            "the review posture is computed through reviewgate at "
            "call time — every output shows its work: citations link "
            "to passages, scores show code and inputs, retrieved "
            "records are bound by digest (ADR-0111)"
        ),
    }


# ---------------------------------------------------------------------------
# Census: the gate as computed data.
# ---------------------------------------------------------------------------

def census():
    return {
        "adapter": ADAPTER,
        "version": VERSION,
        "reviewable_kinds": len(REVIEWABLE_KINDS),
        "kind_ids": list(REVIEWABLE_KINDS),
        "posture": {
            "unreviewable_output_served": False,
            "provenance_stripped": False,
            "memory_cited_as_source": False,
            "score_without_code": False,
            "author_reviews_own_output": False,
            "live_source_fetched": False,
        },
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "adoption_scope": ADOPTION_SCOPE,
    }


__all__ = [
    "VERSION", "ADAPTER", "ADOPTERS", "ADOPTED_FROM_BIRTH",
    "ADOPTION_SCOPE", "REVIEWABLE_KINDS", "KIND_REQUIRED_FIELDS",
    "ReviewGateError", "ReviewRefusal",
    "assert_reviewable", "assert_computation_provenance",
    "record_review", "review_report", "census",
]


def field_review_report():
    """Field-level review census — computed THROUGH fieldreview
    (ADR-0126). Reviewed is a ratchet; the unreviewed count is
    data, never inferred."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.join(_os.path.dirname(__file__), "..", "fieldreview"))
    import fieldreview
    case = fieldreview.open_case(
        "naaccr-tumor-core",
        values={
            "primary-site": {"value": "C50.4", "source": "ai-suggested"},
            "histologic-type": {"value": "8720", "source": "ai-suggested"},
            "date-of-diagnosis": {"value": "2026-01-15", "source": "human-typed"},
            "laterality": {"value": "left", "source": "human-typed"},
            "treatment-first-course": {"value": "surgery", "source": "human-typed"}})
    fieldreview.mark_reviewed(case, "primary-site", by="rev-amina")
    fieldreview.add_comment(case, "histologic-type",
                            "confirm ICD-O-3", by="rev-tunde")
    return {"engine": "fieldreview:" + fieldreview.VERSION,
            "draft": True, "commits": 0,
            "field_sets": sorted(fieldreview.FIELD_SETS),
            "sample_census": fieldreview.review_census(case),
            "comment_chain": fieldreview.verify_comment_chain(case),
            "adopted_from_birth": fieldreview.ADOPTED_FROM_BIRTH}
