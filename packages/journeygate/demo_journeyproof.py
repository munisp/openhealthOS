"""JourneyProof demo (ADR-0129): journeygate's patient-journey
intelligence rail. A journey you cannot recompute is a rumour —
journey models are four-eyes closed data, every event is
DECLARED (milestone + day index, never a wall clock), the
timeline checks its own order (a backward clock refuses naming
the milestone and the delta), drop-off is NAMED never hidden,
variance names delta_days against ratified expected offsets,
and cohort views hold the k-anonymity floor. Live EHR feeds are
stated unverified.

Eight drills:
1. journey-models-are-closed-four-eyes-data
2. events-declared-only-absence-named
3. timeline-order-checked-backward-clock-refuses
4. drop-off-named-never-hidden
5. variance-names-delta-days
6. live-ehr-feed-unverified (amber)
7. adoption-real-panelcare-journey-report
8. census
"""

import copy
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "payloadio"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "journeygate"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "panelcare"))

import payloadio  # noqa: E402
import journeygate  # noqa: E402
import panelcare  # noqa: E402

DEMO_VERSION = "journeyproof-demo@1.0.0"
CLOCK = "2026-12-31T00:00:00Z"
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "apps",
                   "pwa", "journeyproof.json")

MECHANISM = {
    "name": "journeygate-patient-journey-intelligence",
    "port": "packages/journeygate",
    "engine": "stdlib-exact — deterministic DRAFT analytics; "
              "journey models are four-eyes closed data",
    "pattern": "the rail names the drop-off and the delta; a "
               "small cohort is a list of people, not a "
               "statistic",
    "adopted_by": "panelcare journey-report — first site, "
                  "from the rail's demo wave",
}

TRUTH = {
    "drill_names": [
        "journey-models-are-closed-four-eyes-data",
        "events-declared-only-absence-named",
        "timeline-order-checked-backward-clock-refuses",
        "drop-off-named-never-hidden",
        "variance-names-delta-days",
        "live-ehr-feed-unverified",
        "adoption-real-panelcare-journey-report",
        "census",
    ],
    "severities": ["green", "green", "green", "green", "green",
                   "amber", "green", "green"],
}

EVENTS = [{"milestone": "booking", "day": 10},
          {"milestone": "anc-1", "day": 12},
          {"milestone": "anc-4", "day": 140},
          {"milestone": "delivery", "day": 295}]


def _stamp(body):
    body["sha256"] = hashlib.sha256(json.dumps(
        body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return body


def _drill_models_closed_four_eyes():
    refusals = []
    try:
        journeygate.get_model("ghost-model")
        refusals.append(None)
    except journeygate.JourneyError as exc:
        refusals.append(str(exc))
    ghost = copy.deepcopy(journeygate.JOURNEY_MODELS)
    ghost["ghost-model"] = {"name": "g", "anchor": "a",
                            "milestones": ("a",),
                            "expected_days": {"a": 0},
                            "ratified_by": ("one",)}
    try:
        journeygate.get_model("ghost-model", ghost)
        refusals.append(None)
    except journeygate.JourneyError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and all(len(e["ratified_by"]) >= 2
                    for e in journeygate.JOURNEY_MODELS.values()))
    return {"name": "journey-models-are-closed-four-eyes-data",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "models": sorted(journeygate.JOURNEY_MODELS),
            "refusals": refusals,
            "evidence": [
                "an unknown model refuses naming candidates — "
                "absence is not a value",
                "an unratified model refuses; every live entry "
                "carries two named ratifiers"]}


def _drill_events_declared_only():
    refusals = []
    for bad in ("the notes", [], True):
        try:
            journeygate.build_timeline("PSE-JNY001", bad,
                                       model="anc-pregnancy")
            refusals.append(None)
        except journeygate.JourneyError as exc:
            refusals.append(str(exc))
    bad_ms = [{"milestone": "booking", "day": 1},
              {"milestone": "xray", "day": 2}]
    try:
        journeygate.build_timeline("PSE-JNY001", bad_ms,
                                   model="anc-pregnancy")
        refusals.append(None)
    except journeygate.JourneyError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and "anc-1" in refusals[-1])
    return {"name": "events-declared-only-absence-named",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "prose, bool, and empty event lists refuse — "
                "invents_events is False",
                "an unknown milestone refuses naming the "
                "model's ratified milestones"]}


def _drill_order_checked_backward_clock_refuses():
    bad = [{"milestone": "booking", "day": 10},
           {"milestone": "anc-1", "day": 4}]
    refusals = []
    try:
        journeygate.build_timeline("PSE-JNY001", bad,
                                   model="anc-pregnancy")
        refusals.append(None)
    except journeygate.JourneyError as exc:
        refusals.append(str(exc))
    good = (all(refusals)
            and "anc-1" in refusals[0]
            and "6 days BEFORE" in refusals[0])
    return {"name": "timeline-order-checked-backward-clock-refuses",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "refusals": refusals,
            "evidence": [
                "order is checked, never rewritten — "
                "rewrites_order is False",
                "a backward clock refuses naming the milestone "
                "and the exact delta: anc-1 landed 6 days "
                "BEFORE booking"]}


def _drill_drop_off_named_never_hidden():
    a = journeygate.journey_analytics("PSE-JNY001", EVENTS,
                                      model="anc-pregnancy")
    full = EVENTS + [{"milestone": "pnc", "day": 330}]
    b = journeygate.journey_analytics("PSE-JNY001", full,
                                      model="anc-pregnancy")
    good = (a["drop_off"] == "pnc" and a["complete"] is False
            and b["drop_off"] is None and b["complete"] is True)
    return {"name": "drop-off-named-never-hidden",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "analysis": a,
            "evidence": [
                "the first expected milestone never reached is "
                "NAMED: pnc — hides_drop_offs is False",
                "a complete journey states the absence: "
                "drop_off None, complete True"]}


def _drill_variance_names_delta_days():
    a = journeygate.journey_analytics("PSE-JNY001", EVENTS,
                                      model="anc-pregnancy")
    v = a["variance"]
    good = (a["anchor_day"] == 10
            and v["delivery"]["delta_days"] == 5
            and v["anc-4"]["delta_days"] == 10
            and v["delivery"]["expected_days"] == 280)
    return {"name": "variance-names-delta-days",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "variance": v,
            "evidence": [
                "delivery landed at offset 285 against an "
                "expected 280 — delta_days +5 is data, named",
                "the anchor day (10) is computed from the "
                "declared booking event, never a wall clock"]}


def _drill_live_ehr_feed_unverified():
    refusals = []
    try:
        journeygate.build_timeline("PSE-JNY001", "live-feed",
                                   model="anc-pregnancy")
        refusals.append(None)
    except journeygate.JourneyError as exc:
        refusals.append(str(exc))
    live_status = "live-ehr-feed-unverified"
    good = all(refusals) and live_status == "live-ehr-feed-unverified"
    return {"name": "live-ehr-feed-unverified",
            "fate": "amber" if good else "red",
            "severity": "amber" if good else "red",
            "live_status": live_status, "refusals": refusals,
            "evidence": [
                "AMBER: live EHR-feed connectivity is stated "
                "unverified until an operator pins it "
                "four-eyes — the rail computes against DECLARED "
                "events and says so; never faked green"]}


def _drill_adoption_real_panelcare_journey_report():
    rep = panelcare.journey_report()
    direct = panelcare.journey_report()
    good = (rep == direct
            and rep["engine"] == "journeygate:" + journeygate.VERSION
            and rep["commits"] == 0
            and len(rep["models"]) == 3
            and rep["sample_journey"]["drop_off"] == "pnc")
    return {"name": "adoption-real-panelcare-journey-report",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "engine": rep["engine"], "report": rep,
            "evidence": [
                "panelcare journey_report computes THROUGH "
                "journeygate@%s at call time — byte-identical "
                "on recompute" % journeygate.VERSION,
                "commits stay 0 — the rail names the drop-off; "
                "computed, never replayed"]}


def _drill_census():
    c = journeygate.census()
    good = (c["version"] == "1.0.0" and c["model_count"] == 3
            and c["k_floor"] == 5
            and all(v is False for v in c["posture"].values())
            and len(c["posture"]) == 7
            and c["adopters"] == ["packages/panelcare"]
            and c["adopted_from_birth"] == "wave 65 (ADR-0129)")
    return {"name": "census",
            "fate": "green" if good else "red",
            "severity": "green" if good else "red",
            "version": c["version"], "models": c["models"],
            "model_count": c["model_count"],
            "k_floor": c["k_floor"],
            "posture": c["posture"], "adopters": c["adopters"],
            "adopter_count": c["adopter_count"],
            "adopted_from_birth": c["adopted_from_birth"],
            "scope": c["scope"],
            "evidence": [
                "posture 7 × false — invents-events/rewrites-"
                "order/hides-drop-offs/reads-wall-clock/mixes-"
                "provenance/identifies-cohorts-below-floor/"
                "sells-journeys",
                "models %d, k_floor %d; adopters: %s"
                % (c["model_count"], c["k_floor"], c["adopters"])]}


def run_demo() -> dict:
    body = {
        "demo": DEMO_VERSION,
        "generated_at": CLOCK,
        "mechanism": MECHANISM,
        "adapter": journeygate.census(),
        "source": {"truth": TRUTH},
        "drills": [
            _drill_models_closed_four_eyes(),
            _drill_events_declared_only(),
            _drill_order_checked_backward_clock_refuses(),
            _drill_drop_off_named_never_hidden(),
            _drill_variance_names_delta_days(),
            _drill_live_ehr_feed_unverified(),
            _drill_adoption_real_panelcare_journey_report(),
            _drill_census(),
        ],
        "doctrine": [
            "a journey you cannot recompute is a rumour "
            "(ADR-0129)",
            "every event is declared — milestone and day "
            "index, never a wall clock",
            "order is checked, never rewritten — a backward "
            "clock refuses naming the milestone and the delta",
            "drop-off is named, never hidden — absence is "
            "stated, not smoothed over",
            "variance names delta_days against the ratified "
            "model — a claim you cannot recompute is a "
            "benchmark rumour",
            "a small cohort is a list of people, not a "
            "statistic — the k-anonymity floor refuses below "
            "five",
            "live EHR feeds are stated unverified — never a "
            "silent fallback",
            "a seam unadopted by its own estate is decoration "
            "— panelcare's journey-report computes through "
            "this rail from the rail's demo wave",
        ],
        "self_integrity": {"contract": "compact"},
    }
    return _stamp(body)


def main() -> None:
    body = run_demo()
    payloadio.write_text(OUT, json.dumps(body, sort_keys=True,
                                         separators=(",", ":")))
    print("journeyproof: %d drills, adapter %s, sha %s -> %s"
          % (len(body["drills"]), body["adapter"]["package"],
             body["sha256"][:12], OUT))


if __name__ == "__main__":
    main()
