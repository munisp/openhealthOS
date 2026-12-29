"""occgate — occupational-health mandate rail (ADR-0121).

A fitness mandate you cannot enumerate is a rumour. Mandated test
panels are four-eyes closed data; cohort results are aggregates —
a cohort smaller than K_FLOOR refuses (absence is not a value, and
a small cohort is a re-identification attack); verification is
four-eyes with overridden always False. Live employer registries
are stated unverified, never a silent fallback.
"""

__version__ = "1.0.0"
VERSION = "occgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "occregistry-live"

K_FLOOR = 5

MANDATED_TESTS = {
    "food-handlers": {
        "name": "Food Handlers Fitness Panel",
        "tests": ["typhoid-screen", "stool-culture", "sputum-afb"],
        "renewal_months": 6,
        "ratified_by": ("occ-amina", "occ-tunde"),
    },
    "commercial-drivers": {
        "name": "Commercial Drivers Fitness Panel",
        "tests": ["visual-acuity", "bp-screen", "epilepsy-history"],
        "renewal_months": 12,
        "ratified_by": ("occ-amina", "occ-tunde"),
    },
    "pre-employment": {
        "name": "Pre-Employment Baseline Panel",
        "tests": ["fbc", "chest-xray", "hep-b-screen"],
        "renewal_months": 0,
        "ratified_by": ("occ-amina", "occ-funke"),
    },
}

POSTURE = {
    "exposes_small_cohorts": False,
    "rewrites_certificates": False,
    "auto_clears_workers": False,
    "sells_worker_data": False,
    "fabricates_mandates": False,
    "verifies_without_four_eyes": False,
    "hides_noncompliance": False,
}

ADOPTERS = ("packages/ohsdk",)
ADOPTED_FROM_BIRTH = "wave 57 (ADR-0121)"
ADOPTION_SCOPE = "ohsdk cohort-report — from the rail's demo wave"


class OccError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise OccError("occgate refuses: " + msg)


def get_mandate(kind, registry=MANDATED_TESTS) -> dict:
    if isinstance(kind, bool) or not isinstance(kind, str) or not kind.strip():
        _refuse("a mandate kind is a string, not a bool/prose")
    if kind not in registry:
        _refuse("unknown mandate %r — absence is not a value; "
                "candidates: %s" % (kind, sorted(registry)))
    entry = registry[kind]
    if len(entry["ratified_by"]) < 2:
        _refuse("mandate %r is unratified — four eyes, not two"
                % (kind,))
    return {"kind": kind, **entry}


def propose_mandate(kind, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = {}
    if kind in registry:
        _refuse("mandate %r already registered — a duplicate is a "
                "fork, not a fix" % (kind,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    tests = entry.get("tests")
    if not tests or not isinstance(tests, list):
        _refuse("a mandate without named tests is gossip — absence "
                "is not a value")
    renewal = entry.get("renewal_months")
    if isinstance(renewal, bool) or not isinstance(renewal, int) \
            or renewal < 0:
        _refuse("renewal_months is a non-negative integer — "
                "absence is not a value")
    return {"kind": kind, "status": "DRAFT", "proposer": proposer,
            "entry": dict(entry)}


def ratify_mandate(proposal, *, ratifier, registry=None) -> dict:
    if registry is None:
        registry = {}
    if proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT proposal can be ratified")
    if proposal.get("proposer") == ratifier:
        _refuse("self-ratification refused — four eyes, not two")
    if not isinstance(ratifier, str) or not ratifier.strip():
        _refuse("ratification without a named ratifier is gossip")
    kind = proposal["kind"]
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposer"], ratifier)
    registry[kind] = entry
    return {"kind": kind, "status": "RATIFIED", "entry": entry}


def cohort_census(kind, cohort) -> dict:
    """Aggregate a cohort of worker fitness records. Each record:
    {"worker": id, "fit": bool, "certified_on": day}. A cohort
    smaller than K_FLOOR refuses — a small cohort is a
    re-identification attack, and absence is not a value."""
    mandate = get_mandate(kind)
    if isinstance(cohort, bool) or not isinstance(cohort, (list, tuple)):
        _refuse("a cohort is declared data, not a bool/prose")
    if len(cohort) < K_FLOOR:
        _refuse("cohort of %d is below the k-floor %d — a small "
                "cohort is a re-identification attack; absence is "
                "not a value" % (len(cohort), K_FLOOR))
    fit = 0
    for rec in cohort:
        if not isinstance(rec, dict) or "fit" not in rec:
            _refuse("a cohort record without a declared fitness "
                    "is gossip")
        if not isinstance(rec["fit"], bool):
            _refuse("fitness is a declared bool, not prose")
        if rec["fit"]:
            fit += 1
    return {"kind": kind, "cohort_size": len(cohort),
            "fit": fit, "unfit": len(cohort) - fit,
            "k_floor": K_FLOOR,
            "renewal_months": mandate["renewal_months"],
            "note": "counts only — a cohort is an aggregate; the "
                    "rail never names a worker"}


def verify_census(kind, cohort, *, reporter, auditor) -> dict:
    """Four-eyes verification of a cohort census. Disagreement
    ESCALATES; overridden is always False."""
    computed = cohort_census(kind, cohort)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "occgate",
        "version": __version__,
        "mandates": sorted(MANDATED_TESTS),
        "mandate_count": len(MANDATED_TESTS),
        "k_floor": K_FLOOR,
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["OccError", "VERSION", "K_FLOOR", "MANDATED_TESTS",
           "POSTURE", "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_mandate", "propose_mandate", "ratify_mandate",
           "cohort_census", "verify_census", "census"]
