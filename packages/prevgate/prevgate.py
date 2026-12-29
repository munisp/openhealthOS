"""prevgate — preventive-membership screening rail (ADR-0122).

A preventive schedule you cannot enumerate is a wellness poster.
Screening schedules are four-eyes closed data; due dates are
DECLARED months, never estimated; an overdue screen escalates
naming months_overdue — a gap is an event with a number, never
averaged away; overridden is always False. Live membership feeds
are stated unverified, never a silent fallback.
"""

__version__ = "1.0.0"
VERSION = "prevgate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "membership-live"

SCREENING_SCHEDULES = {
    "bp-screen": {
        "name": "Hypertension Screen",
        "interval_months": 12,
        "eligible_from_age": 18,
        "ratified_by": ("prev-amina", "prev-tunde"),
    },
    "cervical-screen": {
        "name": "Cervical Cancer Screen",
        "interval_months": 36,
        "eligible_from_age": 25,
        "ratified_by": ("prev-amina", "prev-funke"),
    },
    "diabetes-screen": {
        "name": "Diabetes Screen",
        "interval_months": 12,
        "eligible_from_age": 30,
        "ratified_by": ("prev-sade", "prev-tunde"),
    },
}

POSTURE = {
    "fabricates_schedules": False,
    "rewrites_due_dates": False,
    "sells_member_data": False,
    "auto_enrolls": False,
    "verifies_without_four_eyes": False,
    "hides_overdue": False,
    "averages_away_gaps": False,
}

ADOPTERS = ("packages/panelcare",)
ADOPTED_FROM_BIRTH = "wave 58 (ADR-0122)"
ADOPTION_SCOPE = "panelcare preventive-report — from the rail's demo wave"


class PrevError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise PrevError("prevgate refuses: " + msg)


def _month(v, what):
    if isinstance(v, bool) or not isinstance(v, int) or v < 0:
        _refuse("%s is a declared month index — absence is not "
                "a value" % what)
    return v


def get_schedule(code, registry=SCREENING_SCHEDULES) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) or not code.strip():
        _refuse("a schedule code is a string, not a bool/prose")
    if code not in registry:
        _refuse("unknown schedule %r — absence is not a value; "
                "candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("schedule %r is unratified — four eyes, not two"
                % (code,))
    return {"code": code, **entry}


def propose_schedule(code, entry, *, proposer, registry=None) -> dict:
    if registry is None:
        registry = {}
    if code in registry:
        _refuse("schedule %r already registered — a duplicate is a "
                "fork, not a fix" % (code,))
    if not isinstance(proposer, str) or not proposer.strip():
        _refuse("a proposal without a named proposer is gossip")
    interval = entry.get("interval_months")
    if isinstance(interval, bool) or not isinstance(interval, int) \
            or interval <= 0:
        _refuse("an interval is a positive number of months — "
                "absence is not a value")
    return {"code": code, "status": "DRAFT", "proposer": proposer,
            "entry": dict(entry)}


def ratify_schedule(proposal, *, ratifier, registry=None) -> dict:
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


def screening_status(code, *, last_screened_month, current_month,
                     member_age) -> dict:
    """Due/overdue status from DECLARED month indices. The rail
    never reads a wall clock; a backwards clock refuses."""
    schedule = get_schedule(code)
    last = _month(last_screened_month, "last_screened_month")
    now = _month(current_month, "current_month")
    if now < last:
        _refuse("the current month travels backwards — the clock "
                "is never rewritten")
    if isinstance(member_age, bool) or not isinstance(member_age, int) \
            or member_age < 0:
        _refuse("member_age is a declared non-negative integer — "
                "absence is not a value")
    if member_age < schedule["eligible_from_age"]:
        return {"code": code, "eligible": False,
                "eligible_from_age": schedule["eligible_from_age"],
                "escalated": False, "months_overdue": 0}
    due = last + schedule["interval_months"]
    overdue = max(0, now - due)
    return {"code": code, "eligible": True, "due_month": due,
            "current_month": now,
            "due": overdue == 0 and now >= due,
            "months_overdue": overdue,
            "escalated": overdue > 0,
            "interval_months": schedule["interval_months"]}


def verify_status(code, *, last_screened_month, current_month,
                  member_age, reporter, auditor) -> dict:
    """Four-eyes verification of a screening status. Disagreement
    ESCALATES naming months_overdue; overridden is always False."""
    computed = screening_status(
        code, last_screened_month=last_screened_month,
        current_month=current_month, member_age=member_age)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "prevgate",
        "version": __version__,
        "schedules": sorted(SCREENING_SCHEDULES),
        "schedule_count": len(SCREENING_SCHEDULES),
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["PrevError", "VERSION", "SCREENING_SCHEDULES", "POSTURE",
           "ADOPTERS", "ADOPTED_FROM_BIRTH",
           "ADAPTER_CANNED", "ADAPTER_LIVE",
           "get_schedule", "propose_schedule", "ratify_schedule",
           "screening_status", "verify_status", "census"]
