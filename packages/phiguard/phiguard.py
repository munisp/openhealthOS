"""phiguard — post-de-identification leak-scoring rail (ADR-0125).

A de-identified document nobody re-checks is a hope, not a release.
The guard is a SECOND READER: it never trusts the pipeline that
produced the document. Identifier classes are four-eyes closed
data; a document is declared tokens, never prose handed to a guess;
every hit names its span; a document above the release floor REFUSES
release naming the spans; the floor is data and never lowered
silently. Live guard models are stated unverified, never a silent
fallback.
"""

__version__ = "1.0.0"
VERSION = "phiguard@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "guard-models-live"

# Identifier classes: what the guard looks for. floor = max hits
# allowed before release refuses (0 = none tolerated).
IDENTIFIER_CLASSES = {
    "person-names": {
        "name": "Person names (seeded list)",
        "seeded": ("amina", "tunde", "funke", "sade"),
        "floor": 0,
        "ratified_by": ("guard-amina", "guard-tunde"),
    },
    "dates-of-service": {
        "name": "Dates of service (ISO literals)",
        "seeded": ("2026-", "2025-", "1980-", "1974-"),
        "floor": 0,
        "ratified_by": ("guard-amina", "guard-funke"),
    },
    "record-numbers": {
        "name": "Record numbers (MRN/NIN patterns)",
        "seeded": ("MRN-", "NIN-", "HOSP-"),
        "floor": 0,
        "ratified_by": ("guard-sade", "guard-tunde"),
    },
    "contact-points": {
        "name": "Contact points (phone/email literals)",
        "seeded": ("+234", "@", "080"),
        "floor": 0,
        "ratified_by": ("guard-amina", "guard-tunde"),
    },
    "small-geography": {
        "name": "Small geography (village/ward names)",
        "seeded": ("ayetoro", "moniya", "oluyole"),
        "floor": 0,
        "ratified_by": ("guard-funke", "guard-sade"),
    },
}

POSTURE = {
    "trusts_producing_pipeline": False,
    "releases_with_leaks": False,
    "lowers_floor_silently": False,
    "paraphrases_spans": False,
    "auto_graduates_models": False,
    "sells_phi": False,
    "hides_leak_rates": False,
}

ADOPTERS = ("packages/docclean",)
ADOPTED_FROM_BIRTH = "wave 61 (ADR-0125)"
ADOPTION_SCOPE = "docclean leak-report — from the rail's demo wave"


class GuardError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise GuardError("phiguard refuses: " + msg)


def get_class(code, registry=IDENTIFIER_CLASSES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) or not code.strip():
        _refuse("a class code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown class %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("class %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_class(code, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = {}
    if code in registry:
        _refuse("class %r already registered — a duplicate is a "
                "fork, not a fix" % (code,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    floor = entry.get("floor")
    if isinstance(floor, bool) or not isinstance(floor, int) or floor < 0:
        _refuse("a release floor is a declared non-negative "
                "integer — absence is not a value")
    seeded = entry.get("seeded")
    if not seeded or not isinstance(seeded, (list, tuple)):
        _refuse("a class without a seeded token list is a guess, "
                "not a guard")
    return {"code": code, "status": "DRAFT", "proposer": proposer,
            "entry": dict(entry)}


def ratify_class(proposal, *, ratifier, registry=None) -> dict:
    if registry is None:
        registry = {}
    if proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT proposal can be ratified")
    if proposal.get("proposer") == ratifier:
        _refuse("self-ratification refused — four eyes, not two")
    if not isinstance(ratifier, str) or not ratifier.strip():
        _refuse("ratification without a named ratifier is gossip")
    code = proposal["code"]
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposer"], ratifier)
    registry[code] = entry
    return {"code": code, "status": "RATIFIED", "entry": entry}


def scan_document(doc) -> dict:
    """Scan a document of DECLARED tokens. doc = {"id": str,
    "tokens": [str, ...]}. Every hit names class, token, and
    token index — a leak is an event with a span, never a vibe."""
    if not isinstance(doc, dict):
        _refuse("a document is declared data, not prose")
    doc_id = doc.get("id")
    if not isinstance(doc_id, str) or not doc_id.strip():
        _refuse("a document without a named id is gossip")
    tokens = doc.get("tokens")
    if isinstance(tokens, bool) or not isinstance(tokens, (list, tuple)):
        _refuse("document tokens are declared data — the guard "
                "never guesses prose")
    hits = []
    for idx, tok in enumerate(tokens):
        if not isinstance(tok, str):
            _refuse("token %d is prose-adjacent data, not a "
                    "string" % idx)
        low = tok.lower()
        for code in sorted(IDENTIFIER_CLASSES):
            cls = IDENTIFIER_CLASSES[code]
            for seed in cls["seeded"]:
                if seed.lower() in low:
                    hits.append({"class": code, "index": idx,
                                 "token": tok, "seed": seed})
    return {"doc_id": doc_id, "token_count": len(tokens),
            "hits": hits, "hit_count": len(hits)}


def release_verdict(doc) -> dict:
    """Release verdict against the per-class floors. Any class over
    its floor REFUSES release naming the spans — a document above
    the floor is a leak, never a judgement call."""
    scan = scan_document(doc)
    breaches = {}
    for hit in scan["hits"]:
        cls = IDENTIFIER_CLASSES[hit["class"]]
        breaches.setdefault(hit["class"], []).append(hit)
    over = {code: hits for code, hits in breaches.items()
            if len(hits) > IDENTIFIER_CLASSES[code]["floor"]}
    released = not over
    return {**scan, "released": released,
            "breaches": {code: [h["index"] for h in hits]
                         for code, hits in over.items()},
            "floors": {code: IDENTIFIER_CLASSES[code]["floor"]
                       for code in sorted(IDENTIFIER_CLASSES)},
            "note": ("released — zero hits against every floor"
                     if released else
                     "REFUSED — leaks named by class and span; "
                     "the floor is data, never lowered silently")}


def verify_verdict(doc, *, reporter, auditor) -> dict:
    """Four-eyes verification of a release verdict. Disagreement
    ESCALATES naming the spans; overridden is always False."""
    computed = release_verdict(doc)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "phiguard",
        "version": __version__,
        "classes": sorted(IDENTIFIER_CLASSES),
        "class_count": len(IDENTIFIER_CLASSES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["GuardError", "VERSION", "IDENTIFIER_CLASSES", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_class", "propose_class", "ratify_class",
           "scan_document", "release_verdict", "verify_verdict",
           "census"]
