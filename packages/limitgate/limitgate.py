"""limitgate — disclosure-limit rail (ADR-0142).

Minimum necessary is a gate, not a guideline. Each release
purpose carries a ratified, four-eyes allowance of field
classes. A release manifest is checked field by field: an
over-disclosed field REFUSES, naming the field, its class,
and the purpose that disallows it. Absence of an allowance
is absence of permission — never implied.
"""

__version__ = "1.0.0"
VERSION = "limitgate@" + __version__

# Field classes ratified per purpose — minimum necessary as data.
ALLOWANCES = {
    "treatment-continuity": {
        "allowed": ("condition", "medication", "allergy",
                    "encounter-date"),
        "ratified_by": ("lim-yetunde", "lim-musa")},
    "registry-submission": {
        "allowed": ("condition", "encounter-date", "outcome"),
        "ratified_by": ("lim-nneka", "lim-sola")},
    "research-extract": {
        "allowed": ("condition", "age-band", "outcome"),
        "ratified_by": ("lim-yetunde", "lim-nneka")},
    "payer-audit": {
        "allowed": ("procedure", "encounter-date", "cost-band"),
        "ratified_by": ("lim-musa", "lim-sola")},
}

POSTURE = {
    "implies_allowance": False,
    "silent_over_disclosure": False,
    "field_flattening": False,
    "auto_approves": False,
    "non_deterministic_audit": False,
    "unratified_purposes": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/xrelease",)
ADOPTED_FROM_BIRTH = "wave 72 (ADR-0142)"
ADOPTION_SCOPE = "xrelease disclosure-limit-report — first site, from the rail's demo wave"


class LimitError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise LimitError("limitgate refuses: " + msg)


def get_allowance(purpose, registry=ALLOWANCES) -> dict:
    if isinstance(purpose, bool) or not isinstance(purpose, str) \
            or not purpose.strip():
        _refuse("a purpose is a string, not a bool/prose")
    if purpose not in registry:
        _refuse("unknown purpose %r — absence is not permission; "
                "candidates: %s" % (purpose, sorted(registry)))
    entry = registry[purpose]
    if len(entry["ratified_by"]) < 2:
        _refuse("purpose %r is unratified — four eyes, not two"
                % (purpose,))
    return {"purpose": purpose, **entry}


def check_manifest(fields, purpose,
                   registry=ALLOWANCES) -> dict:
    """A manifest is a list of {field, field_class}; every field
    is checked against the purpose allowance. Over-disclosure
    REFUSES naming the field — never quietly dropped."""
    allow = get_allowance(purpose, registry)
    if not isinstance(fields, list) or not fields:
        _refuse("a manifest is a non-empty list of fields — "
                "absence is not a value")
    granted, refused = [], []
    for f in fields:
        if not isinstance(f, dict) or "field" not in f \
                or "field_class" not in f:
            _refuse("each field is typed data with field and "
                    "field_class")
        if f["field_class"] in allow["allowed"]:
            granted.append(f["field"])
        else:
            refused.append({"field": f["field"],
                            "field_class": f["field_class"],
                            "purpose": purpose})
    result = {"engine": VERSION, "purpose": purpose,
              "granted": granted, "refused": refused,
              "counts": {"granted": len(granted),
                         "refused": len(refused)}}
    if refused:
        names = [r["field"] for r in refused]
        result["verdict"] = "REFUSED"
        result["refusal"] = ("over-disclosure refuses: fields %r "
                             "exceed the %r allowance — minimum "
                             "necessary is a gate"
                             % (names, purpose))
    else:
        result["verdict"] = "WITHIN-ALLOWANCE"
    return result


def require_within_allowance(fields, purpose,
                             registry=ALLOWANCES) -> dict:
    """Fail-closed variant for release rails: refuses LOUDLY."""
    result = check_manifest(fields, purpose, registry)
    if result["verdict"] == "REFUSED":
        _refuse(result["refusal"])
    return result


def census() -> dict:
    return {"package": "limitgate",
            "version": __version__,
            "purposes": sorted(ALLOWANCES),
            "purpose_count": len(ALLOWANCES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": ADOPTION_SCOPE}
