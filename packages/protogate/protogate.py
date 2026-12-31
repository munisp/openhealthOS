"""protogate — trial-criteria import rail (ADR-0140).

A criterion you cannot quote is a rumor. Protocol documents
EXTRACT candidate criteria as DRAFT data — every candidate
carries a verbatim quote and span from its source document,
never a paraphrase, never an inference. Extraction is
deterministic: the same document yields the same candidate
digest or the drift is named. Import is a human ceremony:
each criterion is approved by a NAMED reviewer, and import
REFUSES while any candidate is unapproved, naming them.
Approved criteria register THROUGH trialmatch — the engine
never evals code, and absence is not a value.
"""

__version__ = "1.0.0"
VERSION = "protogate@" + __version__

SECTION_KINDS = {
    "inclusion": {"name": "Membership requirement",
                  "ratified_by": ("prt-yetunde", "prt-musa")},
    "exclusion": {"name": "Membership disqualifier",
                  "ratified_by": ("prt-nneka", "prt-sola")},
    "endpoint": {"name": "Declared study outcome",
                 "ratified_by": ("prt-yetunde", "prt-nneka")},
    "schedule": {"name": "Declared visit cadence",
                 "ratified_by": ("prt-musa", "prt-sola")},
}

OPS = ("eq", "gte", "lte", "in")

POSTURE = {
    "infers_criteria": False,
    "paraphrased_quotes": False,
    "silent_skips": False,
    "auto_approval": False,
    "non_deterministic_extract": False,
    "unratified_kinds": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/trialmatch",)
ADOPTED_FROM_BIRTH = "wave 71 (ADR-0140)"
ADOPTION_SCOPE = "trialmatch protocol-import-report — first site, from the rail's demo wave"


class ProtoError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise ProtoError("protogate refuses: " + msg)


def get_kind(code, registry=SECTION_KINDS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a section kind is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown kind %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("kind %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def declare_candidate(document, kind, criterion, quote, span,
                      registry=SECTION_KINDS) -> dict:
    """A candidate is DRAFT data with a verbatim quote — the
    quote must appear at the declared span, never paraphrased."""
    if isinstance(document, bool) or not isinstance(document, str) \
            or not document.strip():
        _refuse("a protocol document is a non-empty string, "
                "not a bool/prose")
    get_kind(kind, registry)
    if not isinstance(criterion, dict) \
            or not {"field", "op", "value"} <= set(criterion):
        _refuse("a criterion is typed data with field/op/value — "
                "never inferred from prose")
    if criterion["op"] not in OPS:
        _refuse("unsupported op %r — candidates: %s"
                % (criterion["op"], list(OPS)))
    if not isinstance(quote, str) or not quote.strip():
        _refuse("a quote is verbatim text — absence is not a value")
    if not isinstance(span, (list, tuple)) or len(span) != 2:
        _refuse("a span is [start, end) — provenance is a proof "
                "obligation")
    start, end = span
    if isinstance(start, bool) or isinstance(end, bool) \
            or not isinstance(start, int) or not isinstance(end, int) \
            or start < 0 or end <= start or end > len(document):
        _refuse("span %r is out of bounds — a quote must be "
                "recomputable" % (list(span),))
    if document[start:end] != quote:
        _refuse("quote does not match span %r — paraphrase is not "
                "evidence" % (list(span),))
    return {"kind": kind, "criterion": dict(criterion),
            "quote": quote, "span": [start, end],
            "status": "DRAFT", "approvals": []}


def extract_digest(candidates) -> str:
    import hashlib as _hl, json as _js
    return _hl.sha256(_js.dumps(
        [{"k": c["kind"], "c": c["criterion"], "s": c["span"]}
         for c in candidates],
        sort_keys=True).encode()).hexdigest()


def approve(candidates, index, *, reviewer) -> list:
    """Approve ONE candidate by a NAMED human — never bulk,
    never automatic."""
    if not isinstance(reviewer, str) or not reviewer.strip():
        _refuse("approval requires a named reviewer — four eyes, "
                "not autocomplete")
    if isinstance(index, bool) or not isinstance(index, int) \
            or not 0 <= index < len(candidates):
        _refuse("candidate index %r is out of range — approvals "
                "are per-criterion" % (index,))
    out = [dict(c, approvals=list(c["approvals"]))
           for c in candidates]
    out[index]["approvals"].append(reviewer)
    out[index]["status"] = "APPROVED"
    return out


def import_criteria(candidates, *, protocol_id, protocol_version,
                    registry=SECTION_KINDS) -> dict:
    """Import REFUSES while any candidate is unapproved, naming
    every index. Approved criteria become register-ready typed
    data — inclusion/exclusion lists, endpoints and schedules
    stay declared metadata."""
    if not protocol_id or not protocol_version:
        _refuse("protocol id and version are required — criteria "
                "drift without them")
    unapproved = [i for i, c in enumerate(candidates)
                  if c["status"] != "APPROVED"]
    if unapproved:
        _refuse("unapproved candidates %s — import is a human "
                "ceremony" % (unapproved,))
    inclusion, exclusion, endpoints, schedules = [], [], [], []
    for c in candidates:
        get_kind(c["kind"], registry)
        if c["kind"] == "inclusion":
            inclusion.append(c["criterion"])
        elif c["kind"] == "exclusion":
            exclusion.append(c["criterion"])
        elif c["kind"] == "endpoint":
            endpoints.append(c["criterion"])
        else:
            schedules.append(c["criterion"])
    return {"engine": VERSION, "protocol_id": protocol_id,
            "protocol_version": protocol_version,
            "inclusion": inclusion, "exclusion": exclusion,
            "endpoints": endpoints, "schedules": schedules,
            "extract_digest": extract_digest(candidates),
            "status": "IMPORTED"}


def census() -> dict:
    return {"package": "protogate",
            "version": __version__,
            "kinds": sorted(SECTION_KINDS),
            "kind_count": len(SECTION_KINDS),
            "ops": list(OPS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
