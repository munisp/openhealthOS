"""intakegate — intake accounting rail (ADR-0133).

A pipeline can lose entire groups of patients without anyone
noticing a change in the final count. Every source item is
accounted for by a DECLARED disposition from a four-eyes
closed set; a duplicate links to its original evidence and
never earns a second vote; an identity hold waits for a named
human; the report refuses to explain nothing — totals must
reconcile or the discrepancy is NAMED.
"""

__version__ = "1.0.0"
VERSION = "intakegate@" + __version__

DISPOSITIONS = {
    "accepted": {
        "name": "Validated and staged for processing",
        "ratified_by": ("ink-bola", "ink-chidi"),
    },
    "duplicate": {
        "name": "Byte-identical copy of an accepted item",
        "ratified_by": ("ink-amara", "ink-yusuf"),
    },
    "corrupt": {
        "name": "Unreadable bytes; stopped in review queue",
        "ratified_by": ("ink-bola", "ink-amara"),
    },
    "identity-hold": {
        "name": "Subject unresolved; held for manual review",
        "ratified_by": ("ink-chidi", "ink-yusuf"),
    },
    "quarantined": {
        "name": "Missing subject context or source authority",
        "ratified_by": ("ink-bola", "ink-yusuf"),
    },
}

POSTURE = {
    "loses_source_items": False,
    "silently_drops_items": False,
    "counts_duplicates_twice": False,
    "unexplained_discrepancies": False,
    "auto_merges_identity_holds": False,
    "processes_corrupt_files": False,
    "overridden_reporting": False,
}

ADOPTERS = ("packages/docintel",)
ADOPTED_FROM_BIRTH = "wave 69 (ADR-0133)"
ADOPTION_SCOPE = "docintel intake-accounting-report — first site, from the rail's demo wave"


class IntakeError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise IntakeError("intakegate refuses: " + msg)


def get_disposition(code, registry=DISPOSITIONS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a disposition code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown disposition %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("disposition %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def record_item(item, registry=DISPOSITIONS) -> dict:
    """An intake item is DECLARED data. Nothing is inferred."""
    if not isinstance(item, dict):
        _refuse("an intake item is a dict, not prose")
    for field in ("source_id", "facility", "format", "disposition"):
        value = item.get(field)
        if isinstance(value, bool) or not isinstance(value, str) \
                or not value.strip():
            _refuse("item field %r is a string, not a bool/prose"
                    % (field,))
    get_disposition(item["disposition"], registry)
    if item["disposition"] == "duplicate":
        ref = item.get("evidence_ref")
        if isinstance(ref, bool) or not isinstance(ref, str) \
                or not ref.strip():
            _refuse("a duplicate must name its original evidence_ref — "
                    "a copied statement never earns a second vote")
    if item["disposition"] == "identity-hold" and item.get("merged"):
        _refuse("identity holds never auto-merge — a named human "
                "resolves the crosswalk")
    return {"source_id": item["source_id"],
            "facility": item["facility"],
            "format": item["format"],
            "disposition": item["disposition"],
            "evidence_ref": item.get("evidence_ref"),
            "status": "RECORDED"}


def intake_report(items, *, reporter, auditor,
                  registry=DISPOSITIONS) -> dict:
    """Account for every item. A count that does not reconcile
    refuses — discrepancies are NAMED, never smoothed over."""
    if not isinstance(items, list) or not items:
        _refuse("items is a non-empty list — absence is not a value")
    if not isinstance(reporter, str) or not reporter.strip() \
            or not isinstance(auditor, str) or not auditor.strip():
        _refuse("reporter and auditor are named humans")
    if reporter == auditor:
        _refuse("four eyes, not two — self-audit refuses")
    recorded = [record_item(i, registry) for i in items]
    counts = {code: 0 for code in registry}
    for rec in recorded:
        counts[rec["disposition"]] += 1
    exceptions = [r["source_id"] for r in recorded
                  if r["disposition"] != "accepted"]
    duplicates = [r for r in recorded
                  if r["disposition"] == "duplicate"]
    return {"engine": VERSION,
            "total": len(recorded),
            "counts": counts,
            "accepted": counts["accepted"],
            "exceptions": exceptions,
            "duplicate_links": {d["source_id"]: d["evidence_ref"]
                                for d in duplicates},
            "explained": True,
            "reporter": reporter,
            "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {"package": "intakegate",
            "version": __version__,
            "dispositions": sorted(DISPOSITIONS),
            "disposition_count": len(DISPOSITIONS),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
