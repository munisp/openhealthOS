"""evidencegate — conflicting-fact resolution rail (ADR-0135).

A registry stage is a decision, not a scrape. Candidate values
are PROPOSED with their supporting and opposing passages — a
copied document never earns a second vote — and conflicting
candidates stay PENDING on the reviewer screen. A qualified
reviewer decides with a recorded reason; the decision is
append-only (the old value is superseded, never erased); a
stale edit refuses naming the current revision.
"""

__version__ = "1.0.0"
VERSION = "evidencegate@" + __version__

DECISIONS = {
    "accept": {"name": "Take the proposed value as-is",
               "ratified_by": ("evd-kemi", "evd-seun")},
    "correct": {"name": "Substitute a documented value",
                "ratified_by": ("evd-funmi", "evd-obi")},
    "defer": {"name": "Hold for more evidence",
              "ratified_by": ("evd-kemi", "evd-funmi")},
    "reject": {"name": "Refuse the proposal entirely",
               "ratified_by": ("evd-seun", "evd-obi")},
}

POSTURE = {
    "auto_resolves_conflicts": False,
    "silent_overwrite": False,
    "loses_prior_value": False,
    "accepts_without_reason": False,
    "self_review": False,
    "counts_copy_as_evidence": False,
    "overridden_decisions": False,
}

ADOPTERS = ("packages/adjudicator",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0135)"
ADOPTION_SCOPE = "adjudicator evidence-decision-report — first site, from the rail's demo wave"


class EvidenceError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise EvidenceError("evidencegate refuses: " + msg)


def get_decision(code, registry=DECISIONS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a decision code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown decision %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("decision %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_fact(field, candidates, registry=DECISIONS) -> dict:
    """A fact is PROPOSED as DRAFT with its evidence. Copies of
    one document collapse to a single citation — a copied
    statement never earns an extra vote."""
    if isinstance(field, bool) or not isinstance(field, str) \
            or not field.strip():
        _refuse("a field name is a string, not a bool/prose")
    if not isinstance(candidates, list) or not candidates:
        _refuse("candidates is a non-empty list — absence is not a value")
    seen_sources = set()
    cleaned = []
    for cand in candidates:
        if not isinstance(cand, dict):
            _refuse("a candidate is a dict, not prose")
        value = cand.get("value")
        if isinstance(value, bool) or not isinstance(value, str) \
                or not value.strip():
            _refuse("candidate value is a string, not a bool/prose")
        source = cand.get("source")
        if isinstance(source, bool) or not isinstance(source, str) \
                or not source.strip():
            _refuse("candidate source is a string — evidence is a "
                    "proof obligation")
        if source in seen_sources:
            continue  # a copy never votes twice
        seen_sources.add(source)
        cleaned.append({"value": value, "source": source})
    values = {c["value"] for c in cleaned}
    status = "DRAFT" if len(values) == 1 else "PENDING"
    return {"field": field, "candidates": cleaned,
            "distinct_values": sorted(values),
            "status": status, "revision": 0,
            "history": []}


def decide(proposal, *, decision, by, witness, reason,
           new_value=None, registry=DECISIONS) -> dict:
    """A decision is a recorded four-eyes act with a reason.
    Append-only: the old value is superseded, never erased."""
    if not isinstance(proposal, dict) or "status" not in proposal:
        _refuse("decide takes a proposal from propose_fact")
    get_decision(decision, registry)
    if not isinstance(by, str) or not by.strip() \
            or not isinstance(witness, str) or not witness.strip():
        _refuse("decider and witness are named humans")
    if by == witness:
        _refuse("four eyes, not two — self-review refuses")
    if not isinstance(reason, str) or not reason.strip():
        _refuse("a decision without a reason refuses — the record "
                "is the product")
    if decision == "correct":
        if isinstance(new_value, bool) or not isinstance(new_value, str) \
                or not new_value.strip():
            _refuse("a correction must name the new documented value")
    chosen = None
    if decision == "accept":
        if len(proposal["distinct_values"]) != 1:
            _refuse("accept requires one distinct value — conflicting "
                    "candidates stay PENDING until a reviewer picks")
        chosen = proposal["distinct_values"][0]
    elif decision == "correct":
        chosen = new_value
    status = {"accept": "DECIDED", "correct": "DECIDED",
              "defer": "PENDING", "reject": "REJECTED"}[decision]
    history = list(proposal["history"])
    superseded = proposal.get("decided_value")
    history.append({"revision": proposal["revision"],
                    "decision": decision, "by": by,
                    "witness": witness, "reason": reason,
                    "superseded_value": superseded})
    return {**proposal, "status": status,
            "revision": proposal["revision"] + 1,
            "decided_value": chosen if decision in ("accept",
                                                    "correct")
            else proposal.get("decided_value"),
            "history": history, "overridden": False}


def verify_revision(proposal, *, expected_revision) -> dict:
    """Version checks for edits: a stale edit refuses naming the
    current revision — the first writer wins, the second compares."""
    if isinstance(expected_revision, bool) \
            or not isinstance(expected_revision, int) \
            or expected_revision < 0:
        _refuse("expected_revision is a non-negative int")
    current = proposal.get("revision")
    if expected_revision != current:
        _refuse("stale edit — the fact is at revision %d, you "
                "offered %d; compare revisions, never lose the first"
                % (current, expected_revision))
    return {"field": proposal["field"], "revision": current,
            "conflict": False}


def verify_conflicts(proposals, *, reporter, auditor) -> dict:
    if not isinstance(proposals, list) or not proposals:
        _refuse("proposals is a non-empty list — absence is not a value")
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    pending = [p["field"] for p in proposals
               if p["status"] == "PENDING"]
    return {"engine": VERSION,
            "total": len(proposals),
            "pending": pending,
            "decided": [p["field"] for p in proposals
                        if p["status"] == "DECIDED"],
            "auto_resolved": False,
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "evidencegate",
            "version": __version__,
            "decisions": sorted(DECISIONS),
            "decision_count": len(DECISIONS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
