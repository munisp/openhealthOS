"""lineagegate — lineage resolution rail (ADR-0137).

"Any data generated at one point in time needs to be traced
back to its own source." A published fact with no resolvable
locator is an orphan, and one orphan stops the whole
publication — named, never silently dropped. The locator is
immutable: source version, field path or page coordinates,
processing run, rule or model version, reviewer action.
"""

__version__ = "1.0.0"
VERSION = "lineagegate@" + __version__

LOCATOR_FIELDS = {
    "source_version": {"name": "Immutable source revision",
                       "ratified_by": ("lin-joke", "lin-dami")},
    "field_path": {"name": "Field path or page coordinates",
                   "ratified_by": ("lin-wale", "lin-zara")},
    "processing_run": {"name": "The run that produced the fact",
                       "ratified_by": ("lin-joke", "lin-wale")},
    "rule_or_model_version": {"name": "Versioned rule or model",
                              "ratified_by": ("lin-dami", "lin-zara")},
    "reviewer_action": {"name": "The recorded review decision",
                        "ratified_by": ("lin-joke", "lin-zara")},
}

POSTURE = {
    "publishes_orphans": False,
    "silent_drop": False,
    "mutable_locator": False,
    "loses_revision_link": False,
    "infers_provenance": False,
    "embeds_source_text": False,
    "overridden_publication": False,
}

ADOPTERS = ("packages/datasetforge",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0137)"
ADOPTION_SCOPE = "datasetforge lineage-resolution-report — first site, from the rail's demo wave"


class LineageError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise LineageError("lineagegate refuses: " + msg)


def get_locator_field(code, registry=LOCATOR_FIELDS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a locator field is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown locator field %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("locator field %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def declare_fact(fact, registry=LOCATOR_FIELDS) -> dict:
    """A fact declares its locator up front. A locator with a
    missing link is refused, not repaired by guesswork."""
    if not isinstance(fact, dict):
        _refuse("a fact is a dict, not prose")
    for field in ("id", "value"):
        value = fact.get(field)
        if isinstance(value, bool) or not isinstance(value, str) \
                or not value.strip():
            _refuse("fact %r is a string, not a bool/prose" % field)
    locator = fact.get("locator")
    if not isinstance(locator, dict):
        _refuse("fact %r has no locator — provenance is never "
                "inferred" % (fact.get("id"),))
    for field in registry:
        if field not in locator:
            _refuse("fact %r locator lacks %r — a broken link is "
                    "named, never patched" % (fact["id"], field))
        value = locator[field]
        if isinstance(value, bool) or not isinstance(value, str) \
                or not value.strip():
            _refuse("fact %r locator %r is a string, not a "
                    "bool/prose" % (fact["id"], field))
    if "source_text" in fact:
        _refuse("facts carry references, never embedded source text")
    return {"id": fact["id"], "value": fact["value"],
            "locator": dict(locator), "status": "DECLARED"}


def resolve_fact(fact, registry=LOCATOR_FIELDS) -> dict:
    declared = declare_fact(fact, registry)
    return {"id": declared["id"], "resolvable": True,
            "locator": declared["locator"]}


def publish(facts, *, by, witness, registry=LOCATOR_FIELDS) -> dict:
    """Publish only if EVERY fact resolves. One orphan blocks
    the whole publication and names its broken link — 100%
    resolvable citations is a gate, not a target."""
    if not isinstance(facts, list) or not facts:
        _refuse("facts is a non-empty list — absence is not a value")
    if not isinstance(by, str) or not by.strip() \
            or not isinstance(witness, str) or not witness.strip():
        _refuse("publisher and witness are named humans")
    if by == witness:
        _refuse("four eyes, not two — self-publication refuses")
    orphans = []
    resolved = []
    for fact in facts:
        try:
            resolved.append(resolve_fact(fact, registry))
        except LineageError:
            orphans.append(fact.get("id")
                           if isinstance(fact, dict) else None)
    if orphans:
        _refuse("publication blocked — %d orphan fact(s) with "
                "broken links: %s" % (len(orphans),
                                      ", ".join(str(o) for o in orphans)))
    return {"engine": VERSION,
            "published": [r["id"] for r in resolved],
            "resolvable": "100%",
            "orphans": [],
            "published_by": by, "witness": witness,
            "overridden": False}


def verify_lineage(facts, *, reporter, auditor,
                   registry=LOCATOR_FIELDS) -> dict:
    if not isinstance(facts, list) or not facts:
        _refuse("facts is a non-empty list — absence is not a value")
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    orphans = []
    for fact in facts:
        try:
            resolve_fact(fact, registry)
        except LineageError:
            orphans.append(fact.get("id")
                           if isinstance(fact, dict) else None)
    return {"engine": VERSION,
            "total": len(facts),
            "orphans": orphans,
            "resolvable_pct": (100.0 * (len(facts) - len(orphans))
                               / len(facts)),
            "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "lineagegate",
            "version": __version__,
            "locator_fields": sorted(LOCATOR_FIELDS),
            "locator_field_count": len(LOCATOR_FIELDS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
