"""navgate — surface navigation-governance rail (ADR-0157).

A page you cannot reach is a feature that does not exist.
User surfaces are closed four-eyes data; link audits are
COMPUTED — an orphan link REFUSES NAMED, an unreachable
route is NAMED, never silently dropped. The hub is the one
front door; live user navigation flows are stated
unverified.
"""

__version__ = "1.0.0"
VERSION = "navgate@" + __version__

ROUTES = {
    "hub": {"page": "apps/pwa/hub.html",
            "ratified_by": ("ux-amara", "ux-tobi")},
    "tasks": {"page": "apps/pwa/index.html#/tasks",
              "ratified_by": ("ux-amara", "ux-tobi")},
    "patients": {"page": "apps/pwa/index.html#/patients",
                 "ratified_by": ("ux-tobi", "ux-chidi")},
    "encounters": {"page": "apps/pwa/index.html#/encounters",
                   "ratified_by": ("ux-amara", "ux-chidi")},
    "sync": {"page": "apps/pwa/index.html#/sync",
             "ratified_by": ("ux-tobi", "ux-chidi")},
    "traveler": {"page": "apps/pwa/traveler.html",
                 "ratified_by": ("ux-amara", "ux-chidi")},
    "telemed": {"page": "apps/pwa/telemed.html",
                "ratified_by": ("ux-amara", "ux-tobi")},
    "radiology": {"page": "apps/pwa/radiology.html",
                  "ratified_by": ("ux-tobi", "ux-chidi")},
}

HUB = "hub"

POSTURE = {
    "unregistered_surfaces": False,
    "silent_orphans": False,
    "dead_routes": False,
    "unratified_routes": False,
    "non_deterministic_audit": False,
    "prose_absorbed": False,
    "overridden_counts": False,
}

ADOPTERS = ("packages/proofindex",)
ADOPTED_FROM_BIRTH = "wave 74 (ADR-0157)"
ADOPTION_SCOPE = ("proofindex surface-report — first site, "
                  "from the rail's demo wave")


class NavError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise NavError("navgate refuses: " + msg)


def get_route(code, registry=ROUTES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a route is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown route %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("route %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def audit_links(links, registry=ROUTES) -> dict:
    """links: iterable of route codes the hub exposes. An
    orphan link REFUSES NAMED; a registered route no link
    reaches is NAMED unreachable."""
    if isinstance(links, (str, bytes)) \
            or not hasattr(links, "__iter__"):
        _refuse("links are declared data, not prose")
    links = list(links)
    for code in links:
        if isinstance(code, bool) or not isinstance(code, str):
            _refuse("a link is a route code, not a bool/prose")
    orphans = sorted(set(links) - set(registry))
    if orphans:
        _refuse("orphan links NAMED: %r — a page you cannot "
                "reach is a feature that does not exist"
                % (orphans,))
    for code in registry:
        get_route(code, registry)
    unreachable = sorted(set(registry) - set(links)
                         - {HUB})
    return {"engine": VERSION,
            "hub": HUB,
            "linked": sorted(set(links)),
            "unreachable": unreachable,
            "status": "REACHABLE" if not unreachable
            else "GAPPED"}


def census() -> dict:
    return {"version": VERSION,
            "route_count": len(ROUTES),
            "routes": sorted(ROUTES),
            "hub": HUB,
            "posture": dict(POSTURE),
            "adopters": list(ADOPTERS),
            "adopter_count": len(ADOPTERS),
            "adopted_from_birth": ADOPTED_FROM_BIRTH,
            "scope": "8 user surfaces as four-eyes data; "
                     "orphan links refuse named; unreachable "
                     "routes named"}
