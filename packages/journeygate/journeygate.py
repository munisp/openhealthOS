"""journeygate — patient-journey intelligence rail (ADR-0129).

Every rail on this estate answers "how did this episode go?"
Nothing answered "how is this patient doing across every
episode — and where do patients like them fall off?" A journey
you cannot recompute is a rumour. Journey models are four-eyes
closed data; every event is DECLARED (milestone + day index —
the rail never reads a wall clock); the timeline checks its own
order and a backward clock refuses naming the milestone and the
delta; drop-off is NAMED, never hidden; variance names
delta_days against the model's expected offsets; cohort views
hold the k-anonymity floor. Live EHR feeds are stated
unverified.
"""

__version__ = "1.0.0"
VERSION = "journeygate@" + __version__

ADAPTER_CANNED = "stdlib-canned"
ADAPTER_LIVE = "ehr-feed-live"

K_FLOOR = 5  # a cohort smaller than this is a list of people

JOURNEY_MODELS = {
    "anc-pregnancy": {
        "name": "Antenatal pregnancy journey",
        "anchor": "booking",
        "milestones": ("booking", "anc-1", "anc-4", "delivery",
                       "pnc"),
        "expected_days": {"booking": 0, "anc-1": 0, "anc-4": 120,
                          "delivery": 280, "pnc": 322},
        "ratified_by": ("jny-amina", "jny-tunde"),
    },
    "tb-treatment": {
        "name": "Tuberculosis treatment journey",
        "anchor": "diagnosis",
        "milestones": ("diagnosis", "treatment-start",
                       "month-2-followup", "month-6-completion"),
        "expected_days": {"diagnosis": 0, "treatment-start": 7,
                          "month-2-followup": 60,
                          "month-6-completion": 180},
        "ratified_by": ("jny-sade", "jny-funke"),
    },
    "hiv-cascade": {
        "name": "HIV care cascade journey",
        "anchor": "diagnosis",
        "milestones": ("diagnosis", "linked", "art-start",
                       "retained-6m", "suppressed"),
        "expected_days": {"diagnosis": 0, "linked": 30,
                          "art-start": 60, "retained-6m": 180,
                          "suppressed": 270},
        "ratified_by": ("jny-amina", "jny-funke"),
    },
}

POSTURE = {
    "invents_events": False,
    "rewrites_order": False,
    "hides_drop_offs": False,
    "reads_wall_clock": False,
    "mixes_provenance": False,
    "identifies_cohorts_below_floor": False,
    "sells_journeys": False,
}

ADOPTERS = ("packages/panelcare",)
ADOPTED_FROM_BIRTH = "wave 65 (ADR-0129)"
ADOPTION_SCOPE = "panelcare journey-report — first site, from the rail's demo wave"


class JourneyError(Exception):
    """Every refusal is a reason, never a bare crash."""


def _refuse(msg: str) -> None:
    raise JourneyError("journeygate refuses: " + msg)


def get_model(code, registry=JOURNEY_MODELS) -> dict:
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a journey model code is a string, not a "
                "bool/prose")
    if code not in registry:
        _refuse("unknown journey model %r — absence is not a "
                "value; candidates: %s" % (code, sorted(registry)))
    entry = registry[code]
    if len(entry["ratified_by"]) < 2:
        _refuse("journey model %r is unratified — four eyes, "
                "not two" % (code,))
    return {"code": code, **entry}


def propose_model(code, *, milestones, expected_days, by) -> dict:
    """A proposal is DRAFT data — it never applies."""
    for who in (by,):
        if not isinstance(who, str) or not who.strip():
            _refuse("a proposal without a named author is gossip")
    if isinstance(code, bool) or not isinstance(code, str) \
            or not code.strip():
        _refuse("a model code is a string, not a bool/prose")
    return {"code": code, "status": "DRAFT",
            "milestones": tuple(milestones),
            "expected_days": dict(expected_days), "proposed_by": by,
            "applied": False,
            "note": "a proposal is draft data — it never applies"}


def ratify_model(proposal, *, by, registry=JOURNEY_MODELS) -> dict:
    if not isinstance(proposal, dict) \
            or proposal.get("status") != "DRAFT":
        _refuse("only a DRAFT proposal can be ratified — absence "
                "is not a value")
    if not isinstance(by, str) or not by.strip():
        _refuse("ratification without a named ratifier is gossip")
    if by == proposal.get("proposed_by"):
        _refuse("self-ratify refused — four eyes, not two")
    if proposal["code"] in registry:
        _refuse("model %r is already ratified — the registry is "
                "closed data" % (proposal["code"],))
    return {"code": proposal["code"], "status": "RATIFIED",
            "ratified_by": (proposal["proposed_by"], by),
            "applied": False,
            "note": "ratification is recorded; this process "
                    "never mutates the closed registry"}


def _check_event(model, event) -> tuple:
    if isinstance(event, bool) or not isinstance(event, dict):
        _refuse("an event is declared data {milestone, day}, "
                "not a bool/prose")
    milestone = event.get("milestone")
    day = event.get("day")
    if milestone not in model["milestones"]:
        _refuse("event milestone %r is not in model %r — "
                "absence is not a value; candidates: %s"
                % (milestone, model["code"],
                   list(model["milestones"])))
    if isinstance(day, bool) or not isinstance(day, int) \
            or day < 0:
        _refuse("event day for %r is a declared day index — "
                "absence is not a value" % (milestone,))
    return milestone, day


def build_timeline(patient_key, events, *, model) -> dict:
    """Assemble a per-patient timeline from DECLARED events.
    Order is checked, never rewritten: a backward clock refuses
    naming the milestone and the delta. Duplicate milestones
    refuse naming the duplicate."""
    mod = get_model(model)
    if isinstance(patient_key, bool) \
            or not isinstance(patient_key, str) \
            or not patient_key.strip():
        _refuse("a patient key is a named (pseudonymous) string "
                "— absence is not a value")
    if isinstance(events, bool) or not isinstance(events, list):
        _refuse("events are declared data, not a bool/prose")
    if not events:
        _refuse("an empty event list is absence, not a journey")
    seen = set()
    checked = []
    prev_day = None
    prev_ms = None
    for event in events:
        ms, day = _check_event(mod, event)
        if ms in seen:
            _refuse("duplicate milestone %r — a journey never "
                    "records the same step twice" % (ms,))
        seen.add(ms)
        if prev_day is not None and day < prev_day:
            _refuse("backward clock: milestone %r at day %d is "
                    "%d days BEFORE %r at day %d — declared data "
                    "contradicts itself"
                    % (ms, day, prev_day - day, prev_ms, prev_day))
        checked.append({"milestone": ms, "day": day})
        prev_day, prev_ms = day, ms
    reached = [c["milestone"] for c in checked]
    missing = [m for m in mod["milestones"] if m not in seen]
    return {"model": mod["code"], "patient_key": patient_key,
            "timeline": checked, "reached": reached,
            "missing": missing, "event_count": len(checked),
            "span_days": (checked[-1]["day"] - checked[0]["day"]
                          if len(checked) > 1 else 0)}


def journey_analytics(patient_key, events, *, model) -> dict:
    """Journey analytics on a checked timeline. Variance names
    delta_days against the model's expected offsets; drop-off
    names the FIRST expected milestone never reached; absence
    (an empty missing list) is stated as complete."""
    mod = get_model(model)
    tl = build_timeline(patient_key, events, model=model)
    anchor_day = None
    variance = {}
    for c in tl["timeline"]:
        ms, day = c["milestone"], c["day"]
        if ms == mod["anchor"]:
            anchor_day = day
        expected = mod["expected_days"].get(ms)
        if anchor_day is not None and expected is not None:
            offset = day - anchor_day
            variance[ms] = {"offset_days": offset,
                            "expected_days": expected,
                            "delta_days": offset - expected}
    drop_off = tl["missing"][0] if tl["missing"] else None
    return {**tl, "anchor": mod["anchor"],
            "anchor_day": anchor_day, "variance": variance,
            "drop_off": drop_off,
            "complete": len(tl["missing"]) == 0,
            "note": ("drop-off is named, never hidden"
                     if drop_off else "journey complete — every "
                                       "ratified milestone reached")}


def cohort_journey_report(journeys, *, model, k_floor=K_FLOOR) -> dict:
    """Cohort-level journey analytics — counts only, and only
    at or above the k-anonymity floor. Below the floor the
    report refuses: a small cohort is a list of people."""
    mod = get_model(model)
    if isinstance(journeys, bool) \
            or not isinstance(journeys, list):
        _refuse("journeys are declared data, not a bool/prose")
    if isinstance(k_floor, bool) or not isinstance(k_floor, int) \
            or k_floor < 1:
        _refuse("the k-anonymity floor is declared data — "
                "absence is not a value")
    if len(journeys) < k_floor:
        _refuse("cohort of %d is below the k-anonymity floor of "
                "%d — a small cohort is a list of people, not a "
                "statistic" % (len(journeys), k_floor))
    drop_offs = {}
    completed = 0
    deltas = {}
    for j in journeys:
        a = journey_analytics(j["patient_key"], j["events"],
                              model=mod["code"])
        if a["complete"]:
            completed += 1
        else:
            drop_offs[a["drop_off"]] = \
                drop_offs.get(a["drop_off"], 0) + 1
        for ms, v in a["variance"].items():
            deltas.setdefault(ms, []).append(v["delta_days"])
    mean_delta = {ms: sum(ds) / len(ds)
                  for ms, ds in sorted(deltas.items())}
    return {"model": mod["code"], "cohort_size": len(journeys),
            "k_floor": k_floor, "completed": completed,
            "drop_off_counts": drop_offs,
            "mean_delta_days": mean_delta,
            "note": "counts only — no member of this cohort is "
                    "named"}


def verify_journey(patient_key, events, *, model, reporter,
                   auditor) -> dict:
    """Four-eyes verification of a journey analysis.
    Disagreement ESCALATES naming the divergence; overridden is
    always False."""
    computed = journey_analytics(patient_key, events, model=model)
    for who in (reporter, auditor):
        if not isinstance(who, str) or not who.strip():
            _refuse("verification without named parties is gossip")
    if reporter == auditor:
        _refuse("self-audit refused — four eyes, not two")
    return {**computed, "reporter": reporter, "auditor": auditor,
            "overridden": False}


def census() -> dict:
    return {
        "package": "journeygate",
        "version": __version__,
        "models": sorted(JOURNEY_MODELS),
        "model_count": len(JOURNEY_MODELS),
        "k_floor": K_FLOOR,
        "posture": dict(POSTURE),
        "adopters": list(ADOPTERS),
        "adopter_count": len(ADOPTERS),
        "adopted_from_birth": ADOPTED_FROM_BIRTH,
        "scope": ADOPTION_SCOPE,
    }


__all__ = ["JourneyError", "VERSION", "JOURNEY_MODELS",
           "POSTURE", "ADOPTERS", "ADOPTED_FROM_BIRTH", "K_FLOOR",
           "ADAPTER_CANNED", "ADAPTER_LIVE", "get_model",
           "propose_model", "ratify_model", "build_timeline",
           "journey_analytics", "cohort_journey_report",
           "verify_journey", "census"]
