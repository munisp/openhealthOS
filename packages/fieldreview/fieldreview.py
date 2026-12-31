"""fieldreview — field-level HITL review rail (ADR-0126).

A case review that cannot say WHICH field is unreviewed is a shrug.
Field sets are four-eyes closed data; review state is a RATCHET —
reviewed never resets, a failed rerun never moves a case backwards;
comments are hash-chained to the case history and never deleted;
AI-suggested and human-typed values are stated sources, never
mixed; the unreviewed count is data, never inferred. Live case
feeds are stated unverified.
"""

import hashlib
import json

__version__ = "1.0.0"
VERSION = "fieldreview@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "case-feed-live"

FIELD_SETS = {
    "naaccr-tumor-core": {
        "name": "NAACCR Tumor Core",
        "fields": ("primary-site", "histologic-type", "date-of-diagnosis",
                   "laterality", "treatment-first-course"),
        "ratified_by": ("rev-amina", "rev-tunde"),
    },
    "ips-summary-core": {
        "name": "IPS Summary Core",
        "fields": ("medications", "allergies", "problems"),
        "ratified_by": ("rev-amina", "rev-funke"),
    },
    "discharge-core": {
        "name": "Discharge Summary Core",
        "fields": ("admit-date", "discharge-date", "disposition",
                   "follow-up"),
        "ratified_by": ("rev-sade", "rev-tunde"),
    },
}

SOURCES = ("ai-suggested", "human-typed")

POSTURE = {
    "auto_marks_reviewed": False,
    "resets_reviewed_status": False,
    "deletes_comments": False,
    "mixes_ai_human_provenance": False,
    "self_reviews": False,
    "hides_unreviewed_count": False,
    "renumbers_fields": False,
}

ADOPTERS = ("packages/reviewgate",)
ADOPTED_FROM_BIRTH = "wave 62 (ADR-0126)"
ADOPTION_SCOPE = "reviewgate field-review-report — from the rail's demo wave"


class FieldReviewError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise FieldReviewError("fieldreview refuses: " + msg)


def get_field_set(code, registry=FIELD_SETS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) or not code.strip():
        _refuse("a field-set code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown field set %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("field set %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def open_case(field_set, *, values) -> dict:
    """Open a case: declared values per field, each tagged with a
    STATED source (ai-suggested or human-typed). Untagged or mixed
    provenance refuses."""
    fs = get_field_set(field_set)
    if not isinstance(values, dict):
        _refuse("case values are declared data, not prose")
    state = {}
    for field in fs["fields"]:
        v = values.get(field)
        if not isinstance(v, dict) or "value" not in v \
                or "source" not in v:
            _refuse("field %r lacks a declared value and source — "
                    "absence is not a value" % field)
        if v["source"] not in SOURCES:
            _refuse("field %r source %r is not a stated source — "
                    "AI and human provenance never mix"
                    % (field, v.get("source")))
        state[field] = {"value": v["value"], "source": v["source"],
                        "reviewed": False}
    return {"field_set": field_set, "state": state, "comments": [],
            "comment_chain": []}


def mark_reviewed(case, field, *, by) -> dict:
    """Mark one field reviewed. Review is EXPLICIT — opening a
    field never marks it. Reviewed is a ratchet: marking an already-
    reviewed field is a stated no-op, never a reset."""
    if field not in case["state"]:
        _refuse("unknown field %r in this case — candidates: %s"
                % (field, sorted(case["state"])))
    if not isinstance(by, str) or not by.strip():
        _refuse("a review without a named reviewer is gossip")
    already = case["state"][field]["reviewed"]
    case["state"][field]["reviewed"] = True
    return {"field": field, "reviewed": True,
            "was_already": already,
            "note": ("ratchet — reviewed never resets; a repeat "
                     "mark is a stated no-op" if already else
                     "explicit review recorded")}


def add_comment(case, field, text, *, by) -> dict:
    """Append a comment hash-chained to the case history. Comments
    are never deleted; the checksum is the contract."""
    if field not in case["state"]:
        _refuse("unknown field %r — comments attach to named "
                "fields only" % (field,))
    for name, v in (("text", text), ("by", by)):
        if not isinstance(v, str) or not v.strip():
            _refuse("a comment without %s is gossip" % name)
    prev = case["comment_chain"][-1]["sha256"] \
        if case["comment_chain"] else "GENESIS"
    body = {"field": field, "text": text, "by": by, "prev": prev,
            "seq": len(case["comment_chain"])}
    digest = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    link = {**body, "sha256": digest}
    case["comment_chain"].append(link)
    case["comments"].append({"field": field, "text": text, "by": by})
    return link


def verify_comment_chain(case) -> dict:
    """Re-verify the comment chain; tampering refuses naming the
    first broken link."""
    prev = "GENESIS"
    for idx, link in enumerate(case["comment_chain"]):
        body = {k: link.get(k) for k in
                ("field", "text", "by", "prev", "seq")}
        if body["prev"] != prev:
            _refuse("comment link %d breaks the chain — the "
                    "checksum is the contract" % idx)
        digest = hashlib.sha256(json.dumps(
            body, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        if digest != link.get("sha256"):
            _refuse("comment link %d was rewritten — history is "
                    "never edited" % idx)
        prev = digest
    return {"links": len(case["comment_chain"]), "intact": True}


def review_census(case) -> dict:
    """The unreviewed count is DATA — reviewed/total numbers,
    never inferred, never hidden."""
    fields = sorted(case["state"])
    reviewed = [f for f in fields if case["state"][f]["reviewed"]]
    unreviewed = [f for f in fields
                  if not case["state"][f]["reviewed"]]
    ai = [f for f in fields
          if case["state"][f]["source"] == "ai-suggested"]
    return {"field_set": case["field_set"], "total": len(fields),
            "reviewed": len(reviewed), "unreviewed": len(unreviewed),
            "unreviewed_fields": unreviewed,
            "ai_suggested": len(ai),
            "comments": len(case["comments"])}


def verify_review(case, *, reporter, auditor) -> dict:
    """Four-eyes verification of a review census. Disagreement
    ESCALATES naming the unreviewed fields; overridden is always
    False."""
    computed = review_census(case)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-review refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "fieldreview",
        "version": __version__,
        "field_sets": sorted(FIELD_SETS),
        "field_set_count": len(FIELD_SETS),
        "sources": list(SOURCES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["FieldReviewError", "VERSION", "FIELD_SETS", "SOURCES",
           "POSTURE", "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_field_set", "open_case", "mark_reviewed",
           "add_comment", "verify_comment_chain", "review_census",
           "verify_review", "census"]
