"""audiogate — audio & burned-in-text PHI redaction rail (ADR-0131).

A detector that mutes what no human ratified is an editor with
a finger on the button and no name on the record. Media profiles
are four-eyes closed data; detections PROPOSE spans as DRAFT
data (they never apply); a named human ratifies per span; a
redaction carrying unapproved spans REFUSES and names them;
redacting touches ONLY the approved spans — the residual is
stated, never claimed clean. Live ASR/OCR is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "audiogate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "asr-ocr-live"

SPAN_CLASSES = {
    "person-name": "a spoken or burned-in person name",
    "phone-number": "a spoken or burned-in phone number",
    "facility-name": "a spoken or burned-in facility name",
    "date-of-birth": "a spoken or burned-in date of birth",
    "location": "a spoken or burned-in location",
}

MEDIA_PROFILES = {
    "clinic-voice-note": {
        "name": "Clinic voice note (WhatsApp lane)",
        "kind": "audio",
        "duration_s": 42,
        "ratified_by": ("aud-amina", "aud-tunde"),
    },
    "consultation-recording": {
        "name": "Recorded consultation",
        "kind": "audio",
        "duration_s": 900,
        "ratified_by": ("aud-sade", "aud-funke"),
    },
    "scan-referral-letter": {
        "name": "Scanned referral letter (burned-in header)",
        "kind": "burned-in-text",
        "pages": 1,
        "page_width": 2480,
        "page_height": 3508,
        "ratified_by": ("aud-amina", "aud-funke"),
    },
}

POSTURE = {
    "auto_applies_detections": False,
    "redacts_without_named_human": False,
    "invents_spans": False,
    "rewrites_media_content": False,
    "claims_media_clean": False,
    "mixes_audio_and_burned_in_provenance": False,
    "sells_audio": False,
}

ADOPTERS = ("packages/docclean",)
ADOPTED_FROM_BIRTH = "wave 67 (ADR-0131)"
ADOPTION_SCOPE = "docclean audio-redaction-report — first site, from the rail's demo wave"


class AudioError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise AudioError("audiogate refuses: " + msg)


def get_profile(code, registry=MEDIA_PROFILES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a media-profile code is a string, not a "
                "bool/prose")
    if code not in registry:
        _refuse("unknown media profile %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("media profile %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def _validate_span(profile, span):
    """A span is DECLARED data: closed class, kind matching the
    profile, inside the media's bounds. Anything else refuses
    naming why — the rail never invents or stretches a span."""
    if not isinstance(span, dict):
        _refuse("a span is declared data, not a bool/prose")
    cls = span.get("cls")
    if cls not in SPAN_CLASSES:
        _refuse("span class %r is outside the closed classes — "
                "candidates: %s" % (cls, sorted(SPAN_CLASSES)))
    kind = profile["kind"]
    if kind == "audio":
        if "page" in span or "x" in span:
            _refuse("a rect span on an audio profile mixes "
                    "provenance — mixes_audio_and_burned_in_"
                    "provenance is False")
        start, end = span.get("start_s"), span.get("end_s")
        if isinstance(start, bool) or isinstance(end, bool) \
                or not isinstance(start, (int, float)) \
                or not isinstance(end, (int, float)):
            _refuse("audio span bounds are declared numbers — "
                    "absence is not a value")
        if start < 0 or end <= start \
                or end > profile["duration_s"]:
            _refuse("audio span [%s, %s] is outside the media's "
                    "declared duration %ss — the rail never "
                    "invents span bounds"
                    % (start, end, profile["duration_s"]))
    else:
        if "start_s" in span or "end_s" in span:
            _refuse("a time span on a burned-in-text profile "
                    "mixes provenance — mixes_audio_and_burned_"
                    "in_provenance is False")
        page = span.get("page")
        x, y = span.get("x"), span.get("y")
        w, h = span.get("w"), span.get("h")
        vals = (page, x, y, w, h)
        if any(isinstance(v, bool) or not isinstance(v, (int, float))
               for v in vals):
            _refuse("rect span fields are declared numbers — "
                    "absence is not a value")
        if page < 1 or page > profile["pages"]:
            _refuse("span page %s is outside the media's "
                    "declared pages %s"
                    % (page, profile["pages"]))
        if x < 0 or y < 0 or w <= 0 or h <= 0 \
                or x + w > profile["page_width"] \
                or y + h > profile["page_height"]:
            _refuse("rect span (%s, %s, %s, %s) is outside the "
                    "declared page bounds — the rail never "
                    "invents span bounds" % (x, y, w, h))
    return span


def propose_spans(media, candidates) -> dict:
    """Detections PROPOSE: every declared candidate span is
    validated against the closed classes and the media's bounds.
    The proposal is DRAFT — it never applies.
    candidates: declared list of spans (detector output)."""
    profile = get_profile(media)
    if isinstance(candidates, bool) \
            or not isinstance(candidates, list) \
            or not candidates:
        _refuse("candidate spans are declared data — absence "
                "is not a value")
    proposals = []
    for span in candidates:
        _validate_span(profile, span)
        proposals.append({"span": dict(span), "status": "PROPOSED"})
    return {"media": media, "kind": profile["kind"],
            "proposals": proposals,
            "proposed_count": len(proposals),
            "status": "DRAFT", "applied": False,
            "note": "detections propose — they never apply"}


def ratify_spans(proposal, *, approved_indices, by) -> dict:
    """Ratify a DRAFT proposal per span index. approved_indices:
    declared list of proposal indices a NAMED human ratifies.
    Indices not approved are NAMED as unapproved; approving an
    index the proposal never observed refuses naming it."""
    if not isinstance(proposal, dict) \
            or proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT proposal can be ratified — "
                "absence is not a value")
    if not isinstance(by, str) or not by.strip():
        _refuse("ratification without a named human is gossip")
    if isinstance(approved_indices, bool) \
            or not isinstance(approved_indices, list):
        _refuse("approved indices are a declared list — absence "
                "is not a value")
    n = len(proposal["proposals"])
    for idx in approved_indices:
        if isinstance(idx, bool) or not isinstance(idx, int) \
                or idx < 0 or idx >= n:
            _refuse("approval names span index %r the proposal "
                    "never observed — absence is not a value"
                    % (idx,))
    approved = [i for i in range(n) if i in approved_indices]
    unapproved = [i for i in range(n) if i not in approved_indices]
    return {"media": proposal["media"], "kind": proposal["kind"],
            "spans": [p["span"] for p in proposal["proposals"]],
            "approved": approved, "unapproved": unapproved,
            "ratified_by": by, "status": "RATIFIED",
            "applied": False,
            "note": "unapproved spans are NAMED, never silently "
                    "muted"}


def redact(ratified) -> dict:
    """Redact a RATIFIED set. A set carrying ANY unapproved span
    REFUSES naming every one. Only approved spans are muted or
    blocked; the residual is stated — absence of detections is
    never claimed as absence of PHI."""
    if not isinstance(ratified, dict) \
            or ratified.get("status") != "RATIFIED":
        _refuse("only a RATIFIED set can redact — a draft is a "
                "wish, not a redaction")
    if ratified["unapproved"]:
        _refuse("redaction for media %r carries UNAPPROVED "
                "spans %s — redacts_without_named_human is "
                "False; ratify them or the redaction refuses"
                % (ratified["media"], ratified["unapproved"]))
    spans = [ratified["spans"][i] for i in ratified["approved"]]
    if ratified["kind"] == "audio":
        muted = [{"cls": s["cls"], "start_s": s["start_s"],
                  "end_s": s["end_s"]}
                 for s in sorted(spans, key=lambda s: s["start_s"])]
        redacted_s = round(sum(m["end_s"] - m["start_s"]
                               for m in muted), 6)
        out = {"media": ratified["media"], "kind": "audio",
               "muted": muted, "redacted_s": redacted_s}
    else:
        blocked = [{"cls": s["cls"], "page": s["page"],
                    "x": s["x"], "y": s["y"],
                    "w": s["w"], "h": s["h"]}
                   for s in sorted(spans,
                                   key=lambda s: (s["page"], s["y"],
                                                  s["x"]))]
        out = {"media": ratified["media"],
               "kind": "burned-in-text", "blocked": blocked,
               "blocked_count": len(blocked)}
    return {**out, "ratified_by": ratified["ratified_by"],
            "residual": "stated — absence of detections is not "
                        "absence of PHI",
            "note": "only ratified spans are touched — the "
                    "media itself is never rewritten"}


def redaction_verdict(ratified) -> dict:
    """Release verdict: releasable only when zero unapproved
    spans remain; the verdict never claims the media is clean —
    it states the residual risk."""
    if not isinstance(ratified, dict) \
            or ratified.get("status") != "RATIFIED":
        _refuse("only a RATIFIED set carries a verdict — "
                "absence is not a value")
    releasable = not ratified["unapproved"]
    out = {"media": ratified["media"], "releasable": releasable,
           "unapproved_named": list(ratified["unapproved"]),
           "note": "a release states the residual — it never "
                   "claims clean"}
    if not releasable:
        out["breach"] = ("unapproved spans NAMED: %s"
                         % ratified["unapproved"])
    return out


def verify_redaction(media, candidates, *, approved_indices,
                     reporter, auditor) -> dict:
    """Four-eyes verification of a propose+ratify chain.
    Self-audit refuses; overridden is always False."""
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    proposal = propose_spans(media, candidates)
    rat = ratify_spans(proposal, approved_indices=approved_indices,
                       by=reporter)
    return {**rat, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "audiogate",
        "version": __version__,
        "profiles": sorted(MEDIA_PROFILES),
        "profile_count": len(MEDIA_PROFILES),
        "span_classes": sorted(SPAN_CLASSES),
        "span_class_count": len(SPAN_CLASSES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["AudioError", "VERSION", "MEDIA_PROFILES",
           "SPAN_CLASSES", "POSTURE", "ADOPTERS",
           "ADOPTED_FROM_BIRTH", "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_profile", "propose_spans", "ratify_spans",
           "redact", "redaction_verdict", "verify_redaction",
           "census"]
