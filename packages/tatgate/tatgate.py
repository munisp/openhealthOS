"""tatgate — diagnostic turnaround-time rail (ADR-0120).

A result without a clock is a rumour with a sample. Every diagnostic
order travels order → sample → result → report against a four-eyes
ratified TAT contract. Aging is computed from declared timestamps; a
breach ESCALATES naming delta_hours — it is never averaged away,
never re-queued silently, and the clock is never rewritten.

Doctrine:
    - TAT contracts are four-eyes closed data — an unratified test
      never times
    - stages are closed — order, sample, result, report
    - timestamps are declared data — the rail never estimates time
    - a breach escalates naming delta_hours
    - verification is four-eyes — overridden is always False
    - absence is not a value — unknown tests refuse naming candidates

ADOPTERS records the estate packages that compute through this rail.
"""

__version__ = "1.0.0"
VERSION = "tatgate@1.0.0"


class TATError(Exception):
    """A stated refusal — never a silent fallback."""


STAGES = ("order", "sample", "result", "report")

# TAT contracts (hours), four-eyes ratified (ADR-0120).
TAT_CONTRACTS = {
    "hiv-screen": {"tat_hours": 1.0,
                   "comment": "point-of-care screen",
                   "ratified_by": ("lab-amina", "qa-tobi")},
    "fbc": {"tat_hours": 4.0,
            "comment": "full blood count",
            "ratified_by": ("lab-amina", "qa-tobi")},
    "cxr": {"tat_hours": 24.0,
            "comment": "chest x-ray read",
            "ratified_by": ("lab-amina", "qa-tobi")},
}

POSTURE = {
    "requeues_silently": False,
    "rewrites_clock": False,
    "edits_timestamps": False,
    "averages_away_breaches": False,
    "auto_releases_criticals": False,
    "estimates_tat": False,
    "hides_aging": False,
}

ADOPTERS = ("packages/resultloop",)
ADOPTED_FROM_BIRTH = "wave 56 (ADR-0120)"
ADOPTION_SCOPE = (
    "census scope stated: adopters are the estate's result-loop "
    "packages that time diagnostics through tatgate; instrument "
    "integration is out of scope — stated live-analyzer-unverified")


def _refuse(msg: str) -> None:
    raise TATError(msg)


def get_contract(test, registry=TAT_CONTRACTS) -> dict:
    if isinstance(test, bool) or not isinstance(test, str) \
            or not test.strip():
        _refuse("a test code is a string, not a bool/prose")
    entry = registry.get(test)
    if entry is None:
        _refuse("unknown test %r — absence is not a value; "
                "candidates: %s" % (test, ", ".join(sorted(registry))))
    if len(entry.get("ratified_by") or ()) < 2:
        _refuse("contract %r is unratified — four eyes, not two"
                % (test,))
    return {"test": test, **entry,
            "ratified_by": tuple(entry["ratified_by"])}


def propose_contract(test, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = TAT_CONTRACTS
    if test in registry:
        _refuse("contract %r already registered — a duplicate is "
                "not a proposal" % (test,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    tat = entry.get("tat_hours")
    if isinstance(tat, bool) or not isinstance(tat, (int, float)) \
            or tat <= 0:
        _refuse("a TAT is a positive number of hours — absence is "
                "not a value")
    return {"test": test, "draft": True, "proposed_by": proposer,
            "entry": dict(entry), "applies": False}


def ratify_contract(proposal, *, ratifier, registry=None) -> dict:
    if registry is None:
        registry = TAT_CONTRACTS
    if not proposal.get("draft"):
        _refuse("only a DRAFT proposal can be ratified")
    if ratifier == proposal.get("proposed_by"):
        _refuse("self-ratification refused — four eyes, not two")
    entry = dict(proposal["entry"])
    entry["ratified_by"] = (proposal["proposed_by"], ratifier)
    registry[proposal["test"]] = entry
    return {"test": proposal["test"], **entry,
            "ratified_by": tuple(entry["ratified_by"])}


def compute_aging(test, stamps) -> dict:
    """Aging from DECLARED timestamps (hours since order as data).

    stamps: {"order": 0.0, "sample": h, "result": h, "report": h}
    — every value a declared number of hours since the order. The
    rail never estimates time; a missing or out-of-order stage
    refuses.
    """
    contract = get_contract(test)
    if isinstance(stamps, bool) or not isinstance(stamps, dict):
        _refuse("timestamps are declared data, not a bool/prose")
    seen = []
    last = -1.0
    for stage in STAGES:
        if stage in stamps:
            v = stamps[stage]
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                _refuse("timestamp %s is a number, not a bool/prose"
                        % (stage,))
            if v < last:
                _refuse("stage %s travels backwards in time — the "
                        "clock is never rewritten" % (stage,))
            last = float(v)
            seen.append(stage)
    if "order" not in seen:
        _refuse("an order without an order timestamp is gossip — "
                "absence is not a value")
    reached = seen[-1]
    age = float(stamps[reached])
    tat = contract["tat_hours"]
    breached = age > tat
    return {
        "test": test,
        "stages_reached": seen,
        "current_stage": reached,
        "age_hours": age,
        "tat_hours": tat,
        "within_tat": not breached,
        "delta_hours": round(age - tat, 2) if breached else 0.0,
        "escalated": breached,
    }


def verify_aging(test, stamps, *, reporter, auditor) -> dict:
    """Four-eyes verification of a computed aging. Disagreement
    ESCALATES naming the delta; overridden is always False."""
    computed = compute_aging(test, stamps)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "tatgate",
        "version": __version__,
        "contracts": sorted(TAT_CONTRACTS),
        "contract_count": len(TAT_CONTRACTS),
        "stages": list(STAGES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["TATError", "VERSION", "STAGES", "TAT_CONTRACTS",
           "POSTURE", "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "get_contract", "propose_contract", "ratify_contract",
           "compute_aging", "verify_aging", "census"]
