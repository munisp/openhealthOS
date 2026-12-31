"""archegate — openEHR-style archetyped record rail (ADR-0143).

A record that fits no ratified archetype is not clinical data,
it is prose. Archetypes are closed four-eyes data: declared
slots with required flags. Validation refuses, NAMING the
unknown slot or the missing required one. Flattening is
deterministic — canonical key order, byte-identical digest, or
the drift is named. Absence is not a value.
"""

__version__ = "1.0.0"
VERSION = "archegate@" + __version__

ARCHETYPES = {
    "observation-bp": {
        "name": "Blood pressure observation",
        "slots": {"systolic": True, "diastolic": True,
                  "position": False},
        "ratified_by": ("ark-yetunde", "ark-musa")},
    "encounter-note": {
        "name": "Clinical encounter note",
        "slots": {"encounter_date": True, "note_text": True,
                  "provider_ref": True, "tag": False},
        "ratified_by": ("ark-nneka", "ark-sola")},
}

POSTURE = {
    "infers_slots": False,
    "absorbs_unknown_slots": False,
    "silent_defaults": False,
    "auto_validates": False,
    "non_deterministic_flatten": False,
    "unratified_archetypes": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/lakehouse",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0143)"
ADOPTION_SCOPE = "lakehouse archetype-report — first site, from the rail's demo wave"


class ArcheError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise ArcheError("archegate refuses: " + msg)


def get_archetype(code, registry=ARCHETYPES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("an archetype code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown archetype %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("archetype %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def validate_record(archetype, record,
                    registry=ARCHETYPES) -> dict:
    """Every slot must be declared; every required slot must be
    present and non-empty. Refusals NAME the slot."""
    arch = get_archetype(archetype, registry)
    if not isinstance(record, dict) or not record:
        _refuse("a record is a non-empty dict — absence is not "
                "a value")
    unknown = sorted(set(record) - set(arch["slots"]))
    if unknown:
        _refuse("unknown slots %r for archetype %r — prose is "
                "never absorbed" % (unknown, archetype))
    missing = sorted(k for k, req in arch["slots"].items()
                     if req and (k not in record
                                 or record[k] in (None, "")))
    if missing:
        _refuse("missing required slots %r for archetype %r — "
                "absence is not a value" % (missing, archetype))
    return {"engine": VERSION, "archetype": archetype,
            "slots": sorted(record),
            "status": "VALID", "commits": 0}


def flatten(archetype, record, registry=ARCHETYPES) -> dict:
    """Canonical flatten: validated, sorted keys, byte-identical
    digest across call order."""
    import hashlib as _hl, json as _js
    valid = validate_record(archetype, record, registry)
    flat = {k: record[k] for k in sorted(record)}
    digest = _hl.sha256(_js.dumps(
        flat, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"engine": VERSION, "archetype": valid["archetype"],
            "flat": flat, "digest": digest,
            "status": "FLATTENED"}


def census() -> dict:
    return {"package": "archegate",
            "version": __version__,
            "archetypes": sorted(ARCHETYPES),
            "archetype_count": len(ARCHETYPES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
