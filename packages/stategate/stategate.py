"""stategate — surface-state governance rail (ADR-0158).

World-class UX is defined by its worst states, not its
best screenshot. States are closed four-eyes data; every
user surface declares coverage — a missing state REFUSES
NAMED, never rendered as a blank panel. Undeclared states
refuse. Live device-state coverage is stated unverified.
"""

__version__ = "1.0.0"
VERSION = "stategate@" + __version__

STATES = ("loading", "empty", "error", "offline")

SURFACE_STATES = {
    "hub": {"states": ("loading", "empty", "error", "offline"),
            "ratified_by": ("ux-amara", "ux-tobi")},
    "tasks": {"states": ("loading", "empty", "error", "offline"),
              "ratified_by": ("ux-amara", "ux-tobi")},
    "traveler": {"states": ("loading", "empty", "error"),
                 "ratified_by": ("ux-tobi", "ux-chidi")},
}

POSTURE = {
    "blank_panels": False,
    "silent_missing_states": False,
    "undeclared_states": False,
    "unratified_surfaces": False,
    "non_deterministic_audit": False,
    "prose_absorbed": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/xrelease",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0158)"
ADOPTION_SCOPE = ("xrelease surface-states-report — first "
                  "site, from the rail's demo wave")


class StateError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise StateError("stategate refuses: " + msg)


def get_surface(code, registry=SURFACE_STATES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a surface is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown surface %r — absence is not a "
                "value; candidates: %s"
                % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("surface %r is unratified — four eyes, not "
                "two" % (code,))
    undeclared = sorted(set(entry["states"]) - set(STATES))
    if undeclared:
        _refuse("surface %r declares undeclared states %r — "
                "the registry is malformed"
                % (code, undeclared))
    return {"code": code, **entry}


def audit_surface(surface, registry=SURFACE_STATES) -> dict:
    """Coverage is COMPUTED against the closed state set —
    a missing state is NAMED, never a blank panel."""
    s = get_surface(surface, registry)
    held = set(s["states"])
    missing = sorted(set(STATES) - held)
    return {"engine": VERSION, "surface": surface,
            "held": sorted(held),
            "missing": missing,
            "status": "COVERED" if not missing else "GAPPED"}


def audit_all(registry=SURFACE_STATES) -> dict:
    for code in registry:
        get_surface(code, registry)
    reports = {code: audit_surface(code, registry)
               for code in sorted(registry)}
    gapped = sorted(c for c in reports
                    if reports[c]["status"] == "GAPPED")
    return {"engine": VERSION,
            "surfaces": reports,
            "gapped_surfaces": gapped,
            "gap_names": {c: reports[c]["missing"]
                          for c in gapped}}


def census() -> dict:
    return {"version": VERSION,
            "state_count": len(STATES),
            "states": sorted(STATES),
            "surface_count": len(SURFACE_STATES),
            "surfaces": sorted(SURFACE_STATES),
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "4 states × 3 surfaces; missing states "
                     "named, never blank panels"}
